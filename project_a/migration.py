"""Exercise FY changes with deliberate policy regressions and preserve failing examples."""

from copy import deepcopy
from time import perf_counter

from .tax import calculate, totals


def check_changes(reference, rows):
    results = []
    versions = {
        "Prior-year slab schedule": ("bands", reference["2024"]["bands"]),
        "Prior-year rebate": ("rebate", reference["2024"]["rebate"]),
        "Wrong standard deduction": ("standard", 50000),
    }
    for label, (field, value) in versions.items():
        changed = deepcopy(reference)
        changed["2025"][field] = value
        wrong = []
        for row in rows:
            pair = totals(calculate(row["input"], 2025, changed))
            if pair != row["expected"]:
                wrong.append((row["input"]["salary"], row["expected"][1], pair[1]))
        assert wrong, label
        start = perf_counter()
        changed["2025"][field] = reference["2025"][field]
        for row in rows:
            assert totals(calculate(row["input"], 2025, changed)) == row["expected"]
        elapsed = 1000 * (perf_counter() - start)
        gross, expected, got = wrong[-1]
        results.append(
            f"|{label}|{len(wrong)}/{len(rows)}|{gross:,}|{expected:,}|{got:,}|{elapsed:.2f}|"
        )
    return results
