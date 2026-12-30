"""Optional refresh. The benchmark reads the bundled snapshot offline."""

import gzip
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

FILE = Path(__file__).with_name("nyc.json.gz")
FIELDS = "unique_key,created_date,closed_date,agency,incident_zip,borough,latitude,longitude,complaint_type,descriptor,status,resolution_description"
URL = "https://data.cityofnewyork.us/resource/erm2-nwe9.json"
YEAR = "created_date >= '2023-01-01' AND created_date < '2024-01-01'"


def fetch(select, where, **kw):
    url = (
        URL
        + "?"
        + urlencode(
            {"$" + k: v for k, v in dict(select=select, where=where, **kw).items()}
        )
    )
    with urlopen(url, timeout=120) as response:
        return json.load(response)


def save(counts, rows):
    FILE.write_bytes(gzip.compress(json.dumps([counts, rows]).encode(), mtime=0))


def load():
    return json.loads(gzip.decompress(FILE.read_bytes()))


if __name__ == "__main__":
    counts = fetch(
        "count(*),count(closed_date),count(latitude),count(descriptor),count(incident_zip)",
        YEAR,
    )[0]
    for k, cond in [
        ("reversed", "closed_date < created_date"),
        ("closed_missing", "status='Closed' AND closed_date IS NULL"),
    ]:
        counts[k] = fetch("count(*)", YEAR + " AND " + cond)[0]["count"]
    rows = []
    for m, d in [(i, 1) for i in range(1, 13)] + [(i, 15) for i in range(7, 13)]:
        rows.extend(
            fetch(
                FIELDS,
                f"created_date >= '2023-{m:02}-{d:02}T00:00:00' AND created_date < '2024-01-01T00:00:00'",
                order="created_date,unique_key",
                limit=500,
            )
        )
    save(counts, rows)
