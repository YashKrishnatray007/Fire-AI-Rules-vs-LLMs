"""Frozen expectations and independent official calculator observations."""

import csv
import json

from project_a.tax import ROOT

cases = json.loads((ROOT / "cases.json").read_text())
official = []
for year, filename in [(2024, "official.csv"), (2025, "official_2025.csv")]:
    with (ROOT / filename).open() as source:
        for r in csv.DictReader(source):
            gross = int(r["gross"])
            assert gross - 50000 == int(r["old_net"]) and gross - 75000 == int(
                r["new_net"]
            )
            official.append(
                dict(
                    input=dict(age=35, salary=gross),
                    year=year,
                    expected=[int(r["old"]), int(r["new"])],
                )
            )
