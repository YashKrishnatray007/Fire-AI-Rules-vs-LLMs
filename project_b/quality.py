import random
import re
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from statistics import mean, pstdev

from .snapshot import FIELDS

KINDS = "schema type date swap exact near nulls chronology zip category resolution pii".split()
FIELDS = set(FIELDS.split(","))
PII = re.compile(
    r"\b[\w.+-]{1,64}@[\w.-]{1,253}\.\w+|\b\d{3}[- .]\d{3}[- .]\d{4}\b|(?i:caller|contact): [A-Z][a-z]+ [A-Z][a-z]+"
)
DONE = re.compile(r"\b(completed|resolved|closed|corrected|fixed)\b", re.I)
PREFIX = {
    "100": "MANHATTAN",
    "101": "MANHATTAN",
    "102": "MANHATTAN",
    "103": "STATEN ISLAND",
    "104": "BRONX",
    "112": "BROOKLYN",
    "113": "QUEENS",
    "114": "QUEENS",
    "116": "QUEENS",
}
PAIRS = {
    "HEAT/HOT WATER": {"ENTIRE BUILDING", "APARTMENT ONLY"},
    "Noise - Residential": {
        "Loud Music/Party",
        "Banging/Pounding",
        "Loud Talking",
        "Loud Television",
    },
    "Illegal Parking": {
        "Blocked Hydrant",
        "Blocked Sidewalk",
        "Double Parked Blocking Traffic",
        "Posted Parking Sign Violation",
        "Blocked Bike Lane",
        "Commercial Overnight Parking",
    },
}


def clean(rows):
    out = []
    for r in rows:
        if (
            not all(r.get(k) for k in FIELDS)
            or r["closed_date"] < r["created_date"]
            or r["status"] != "Closed"
        ):
            continue
        if r["borough"] == "Unspecified" or PII.search(r["resolution_description"]):
            continue
        out.append(
            dict(r, latitude=float(r["latitude"]), longitude=float(r["longitude"]))
        )
    return out


def inject(batch, kind, rate=0.1, seed=42):
    """Return copies and the positions changed. Schema and group faults have special scope."""
    if len(batch) < 2 or not 0 < rate <= 1 or kind not in KINDS:
        raise ValueError("unknown fault or invalid rate")
    rows = [r.copy() for r in batch]
    rng = random.Random(seed)
    n = len(rows)
    size = max(1, round(rate * n))
    pool = list(range(n))
    if kind == "schema":
        ids = pool
    elif kind == "date":
        ids = pool[-size:]
    elif kind == "nulls":
        agency = Counter(r["agency"] for r in rows).most_common(1)[0][0]
        pool = [i for i, r in enumerate(rows) if r["agency"] == agency]
        ids = rng.sample(pool, min(size, len(pool)))
    elif kind in ("exact", "near"):
        ids = rng.sample(pool[n // 2 :], min(size, n // 2))
    else:
        ids = rng.sample(pool, size)
    for j, i in enumerate(ids):
        r = rows[i]
        if kind == "schema":
            r["department"] = r.pop("agency")
        elif kind == "type":
            r["latitude"] = str(r["latitude"])
        elif kind == "date":
            r["created_date"] = datetime.fromisoformat(r["created_date"]).strftime(
                "%d/%m/%Y %H:%M"
            )
        elif kind == "swap":
            r["latitude"], r["longitude"] = r["longitude"], r["latitude"]
        elif kind in ("exact", "near"):
            rows[i] = rows[i - n // 2].copy()
            if kind == "near":
                rows[i]["created_date"] = (
                    datetime.fromisoformat(rows[i]["created_date"])
                    - timedelta(seconds=3)
                ).isoformat(timespec="milliseconds")
        elif kind == "nulls":
            r["descriptor"] = None
        elif kind == "chronology":
            r["closed_date"] = (
                datetime.fromisoformat(r["created_date"]) - timedelta(minutes=5)
            ).isoformat(timespec="milliseconds")
        elif kind == "zip":
            r["borough"] = "QUEENS" if r["borough"] != "QUEENS" else "BRONX"
        elif kind == "category":
            r["descriptor"] = (
                "Loud Music/Party"
                if "noise" not in r["complaint_type"].lower()
                and r["descriptor"] != "Loud Music/Party"
                else "ENTIRE BUILDING"
            )
        elif kind == "resolution":
            r.update(
                status="Open",
                resolution_description=[
                    "Work completed and request closed.",
                    "Issue resolved by inspector.",
                    "Crews finished repairs yesterday.",
                ][j % 3],
            )
        elif kind == "pii":
            r["resolution_description"] += (
                " "
                + [
                    "212-555-0142",
                    "alex@example.org",
                    "Caller: Mira Patel",
                    "Spoke with Casey Morgan",
                ][j % 4]
            )
    return rows, set(ids)


def train(rows, raw):
    model = {"null_rate": {}}
    for agency in {r["agency"] for r in raw}:
        group = [r for r in raw if r["agency"] == agency]
        model["null_rate"][agency] = (
            1 + sum(not r.get("descriptor") for r in group)
        ) / (2 + len(group))
    for k in ("latitude", "longitude"):
        vals = [r[k] for r in rows]
        model[k] = mean(vals), pstdev(vals)
    for k in FIELDS:
        model["type_" + k] = Counter(type(r[k]) for r in rows).most_common(1)[0][0]
    model["keys"] = set.intersection(*(set(r) for r in rows))
    model["dates"] = Counter(re.sub("[0-9]", "D", r["created_date"]) for r in rows)
    for a, b in [
        ("incident_zip", "borough"),
        ("complaint_type", "descriptor"),
        ("status", "resolution_description"),
        ("descriptor", "complaint_type"),
    ]:
        freq = defaultdict(Counter)
        for r in rows:
            freq[r[a]][r[b]] += 1
        model[a] = freq
    model["tokens"] = Counter(
        w for r in rows for w in r["resolution_description"].split()
    )
    model["durations"] = [
        (
            datetime.fromisoformat(r["closed_date"])
            - datetime.fromisoformat(r["created_date"])
        ).total_seconds()
        for r in rows
    ]
    model["minimum"] = min(model.pop("durations"))
    return model


def detect(rows, model, family):
    """One pass, alert maps keyed by check and zero-based row."""
    if family not in ("stat", "rule", "hybrid"):
        raise ValueError("Unsupported detector")
    alerts = {k: {} for k in KINDS}
    seen = {}
    groups = defaultdict(list)
    stats = family == "stat"
    hybrid = family == "hybrid"
    for i, r in enumerate(rows):

        def flag(k, why, i=i):
            alerts[k][i] = why

        missing = (model["keys"] if stats else FIELDS) - r.keys()
        if missing:
            flag("schema", "Missing " + ",".join(sorted(missing)))
        lat, lon = r.get("latitude"), r.get("longitude")
        if type(lat) != (model["type_latitude"] if stats else float) or type(lon) != (
            model["type_longitude"] if stats else float
        ):
            flag("type", "Coordinate type differs from expected numeric type")
        elif stats:
            if any(
                abs(r[k] - model[k][0]) > 4 * model[k][1]
                for k in ("latitude", "longitude")
            ):
                flag(
                    "swap",
                    "Coordinate over four standard deviations from training mean",
                )
        elif not (40 <= lat <= 41 and -75 <= lon <= -73):
            flag("swap", "Outside NYC coordinate envelope")
        created = str(r.get("created_date") or "")
        if stats and re.sub("[0-9]", "D", created) not in model["dates"]:
            flag("date", "Unseen timestamp shape")
        try:
            start = datetime.fromisoformat(created)
            if not r.get("closed_date") and r.get("status") in (
                "Open",
                "Pending",
                "In Progress",
                "Assigned",
            ):
                duration = None
            else:
                duration = (
                    datetime.fromisoformat(r["closed_date"]) - start
                ).total_seconds()
            if duration is not None and duration < (model["minimum"] if stats else 0):
                flag("chronology", f"Duration {duration}s below floor")
        except (ValueError, TypeError, KeyError):
            flag("date", "Expected ISO date")
        uid = r.get("unique_key")
        if uid and uid in seen:
            prior = seen[uid]
            similarity = sum(r.get(k) == prior.get(k) for k in FIELDS) / len(FIELDS)
            is_exact = similarity == 1 if stats else r == prior
            if is_exact:
                flag("exact", "Identical prior record with the same request key")
            elif not stats or similarity >= 0.8:
                flag("near", f"Repeated key with {similarity:.0%} matching fields")
        seen[uid] = r
        groups[r.get("agency")].append(i)
        z = str(r.get("incident_zip") or "")
        category = r.get("complaint_type")
        desc = r.get("descriptor")
        if not stats:
            if not re.fullmatch(r"\d{5}", z):
                flag("zip", "Expected five ZIP digits")
            elif z[:3] in PREFIX and PREFIX[z[:3]] != r.get("borough"):
                flag("zip", "Borough differs from ZIP prefix mapping")
            if (
                not hybrid
                and desc
                and category in PAIRS
                and desc not in PAIRS[category]
            ):
                flag("category", "Descriptor outside curated set")
        if stats or hybrid:
            for a, b, k in [
                ("incident_zip", "borough", "zip"),
                ("complaint_type", "descriptor", "category"),
            ]:
                freq = model[a].get(r.get(a), {})
                if k == "category" and hybrid:
                    # Require evidence that the descriptor belongs to another group.
                    reverse = model["descriptor"].get(desc, {})
                    if (
                        desc
                        and category
                        and sum(reverse.values()) >= 5
                        and category not in reverse
                    ):
                        flag(
                            k,
                            f"Descriptor seen {sum(reverse.values())} times, only under other categories",
                        )
                    continue
                if r.get(b) and sum(freq.values()) >= 5 and r[b] not in freq:
                    flag(k, f"Unseen {b} for {a} over {sum(freq.values())} examples")
        text = r.get("resolution_description") or ""
        if stats:
            if r.get("status") not in model["status"]:
                flag("resolution", "Unseen status in reference population")
            if any(w not in model["tokens"] for w in text.split()):
                flag("pii", "Unseen token, review locally")
        else:
            if hybrid:
                text = re.sub(
                    r"\b(?:not|never|hasn't been|isn't)\s+(?:yet\s+)?(?:completed|resolved|closed|corrected|fixed|finished|remedied|repaired)\b",
                    "",
                    text,
                    flags=re.I,
                )
            if r.get("status") in ("Open", "Pending") and (
                DONE.search(text)
                or hybrid
                and re.search(r"finished|remedied|repaired", text, re.I)
            ):
                flag("resolution", "Active status with completion language")
            if hybrid and re.search(
                r"(?i:spoke with|reported by|signed by|my name is|contact person:?|caller is) [A-Z][a-z]+ [A-Z][a-z]+",
                text + " " + (desc or ""),
            ):
                flag("pii", "Possible name after attribution")
            if hybrid and re.search(
                r"(?<!\d)(?:\+?1[ .-]?)?(?:\(\d{3}\)\s*|\d{3})\d{3}[ .-]?\d{4}(?!\d)",
                text + " " + (desc or ""),
            ):
                flag("pii", "Possible phone, value suppressed")
            if PII.search(text + " " + (desc or "")):
                flag("pii", "Possible contact details, value suppressed")
    for agency, indices in groups.items():
        missing = [i for i in indices if not rows[i].get("descriptor")]
        n = len(indices)
        p = model["null_rate"].get(agency, 0.05)
        bound = (
            max(2, n * p + 3 * (n * p * (1 - p)) ** 0.5) if stats or hybrid else 0.2 * n
        )
        if len(missing) > bound:
            for i in missing:
                alerts["nulls"][i] = (
                    f"{agency} missing descriptors {len(missing)}/{len(indices)}"
                )
    return alerts
