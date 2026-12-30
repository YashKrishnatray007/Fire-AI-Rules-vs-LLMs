"""Local CSV adapter. Never include submitted row contents in alerts."""

import csv
import io
import math

from .quality import FIELDS, detect


def audit(text, model):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Choose a nonempty UTF-8 CSV.")
    reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff")), strict=True)
    headers = reader.fieldnames or []
    if len(set(headers)) != len(headers):
        raise ValueError("Duplicate column names. Make each header unique.")
    missing = sorted(FIELDS - set(headers))
    if missing:
        raise ValueError("Missing required columns: " + ", ".join(missing))
    rows = []
    for row in reader:
        if len(rows) >= 5000:
            raise ValueError("Maximum 5,000 records.")
        if None in row or None in row.values():
            raise ValueError(f"Wrong column count at record {len(rows) + 1}.")
        for k in ("latitude", "longitude"):
            try:
                x = float(row[k])
                row[k] = x if math.isfinite(x) else None
            except ValueError:
                row[k] = None
        rows.append(row)
    if not rows:
        raise ValueError("No records after the header.")
    flags = detect(rows, model, "hybrid")
    for i, row in enumerate(rows):
        if not row["unique_key"] or not row["agency"]:
            flags["schema"][i] = "Missing request key or agency"
    details = [
        dict(
            row=i + 1, kind=k, reason=why if k != "nulls" else "Agency descriptor spike"
        )
        for k, group in flags.items()
        for i, why in group.items()
    ]
    return dict(
        rows=len(rows),
        flagged=len({a["row"] for a in details}),
        details=details,
        counts={k: len(v) for k, v in flags.items()},
    )


def sample(batch):
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=sorted(FIELDS))
    writer.writeheader()
    for r in batch:
        writer.writerow(
            {
                k: "'" + v
                if isinstance(v, str) and v.startswith(("=", "+", "-", "@"))
                else v
                for k, v in r.items()
            }
        )
    return output.getvalue()
