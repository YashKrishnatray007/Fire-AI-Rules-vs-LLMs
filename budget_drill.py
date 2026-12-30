"""Replay the Budget migration from a policy containing only FY 2024.

No external service is contacted here. The Gemini comparison reads the same
request evidence as live.evaluate, without spending the quota twice.
"""

import json
from copy import deepcopy
from statistics import median
from time import perf_counter_ns

from live import read_pair
from project_a.llm import query
from project_a.tax import COMPILED, HAND, ROOT, calculate, totals


def prepare(source):
    if source == "Hand":
        return deepcopy(HAND["2025"])
    if source == "Compiled":
        return json.loads((ROOT / "compiled.json").read_text())["2025"]
    raise ValueError("Unknown policy source")


def install(policy, schedule):
    # Do not change the live object until the new schedule has passed checks.
    if schedule != HAND["2025"]:
        raise ValueError("FY 2025 policy differs from the reviewed schedule")
    return {**policy, "2025": deepcopy(schedule)}


def replay(policy, rows):
    silent = invalid = 0
    for row in rows:
        try:
            pair = totals(calculate(row["input"], row["year"], policy))
        except (ValueError, KeyError, ArithmeticError, TypeError):
            invalid += 1
        else:
            silent += pair != row["expected"]
    return silent, invalid


def drill(source, policy, cases, rounds=5):
    before = deepcopy(policy)
    before.pop("2025")
    new_cases = [r for r in cases if r["year"] == 2025]
    stale = replay({**before, "2025": before["2024"]}, new_cases)
    disabled = replay(before, new_cases)
    assert disabled == (0, len(new_cases))
    timings = []
    for _ in range(rounds):
        start = perf_counter_ns()
        active = install(before, prepare(source))
        installed = perf_counter_ns()
        after = replay(active, cases)
        done = perf_counter_ns()
        timings.append(((installed - start) / 1000, (done - installed) / 1e6))
        assert after == (0, 0) and active["2024"] == before["2024"]
    # Restore the original object pointer. Verify that the prior year still works.
    previous = [r for r in cases if r["year"] == 2024]
    assert replay(before, previous) == (0, 0)
    return dict(
        stale=stale[0],
        blocked=disabled[1],
        passed=len(cases),
        install=median(t[0] for t in timings),
        verify=median(t[1] for t in timings),
    )


def paired_model(cases):
    ordered = sorted(
        cases, key=lambda row: (abs(row["input"]["salary"] - 1275000), row["year"])
    )
    by_profile = {}
    for i, row in enumerate(ordered):
        reply = query(row["input"], row["year"], "case" + str(i), False)
        if reply:
            key = json.dumps(row["input"], sort_keys=True)
            by_profile.setdefault(key, {})[row["year"]] = (row, reply)
    pairs = [v for v in by_profile.values() if 2024 in v and 2025 in v]
    if not pairs:
        return "No matched Gemini replies were available. Request latency and model errors are unmeasured."
    wrong_before = wrong_after = invalid = 0
    times = []
    for pair in pairs:
        prior = read_pair(pair[2024][1]["answer"])
        current = read_pair(pair[2025][1]["answer"])
        target = pair[2025][0]["expected"]
        invalid += prior is None or current is None
        wrong_before += prior is not None and prior != target
        wrong_after += current is not None and current != target
        times.append(pair[2025][1]["seconds"] * 1000)
    return (
        f"Gemini returned paired replies for {len(pairs)} identical profiles. "
        f"Using the FY 2024 reply for FY 2025 produced {wrong_before} silent errors. "
        f"After selecting the FY 2025 prompt, {wrong_after} silent errors remained. "
        f"{invalid} pairs included invalid answers. Median FY 2025 response time was {median(times):.1f} ms."
    )


def change_report(cases):
    count = sum(r["year"] == 2025 for r in cases)
    lines = [
        "### Activation and rollback",
        "",
        f"Start with only FY 2024 installed. Compare an accidental fallback against a missing schedule that stops the request. Activate FY 2025 and verify both years. Times are medians of five local runs. Silent errors and blocked requests use {count} FY 2025 cases.",
        "",
        "|Path|Stale silent errors|Missing schedule blocked|Install µs|Two-year replay ms|Passed after change|",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for source, policy in (("Hand", HAND), ("Compiled", COMPILED)):
        m = drill(source, policy, cases)
        lines.append(
            f"|{source}|{m['stale']}|{m['blocked']}|{m['install']:.1f}|{m['verify']:.2f}|{m['passed']}/{len(cases)}|"
        )
    lines += [
        "",
        "The hand path copies the approved table. The compiled path reloads JSON from disk. Both validate the replacement before activation and preserve the old schedule. Rolling back restored all FY 2024 cases. The install timings exclude policy authoring and model generation.",
        "",
        "### Same salary before and after the Budget",
        "",
        "|Gross INR|FY 2024 new tax|FY 2025 new tax|Reduction INR|",
        "|---:|---:|---:|---:|",
    ]
    for salary in (775000, 1275000, 1285000, 1800000, 5125000):
        tax = [
            calculate({"age": 35, "salary": salary}, y)["new"]["payable"]
            for y in (2024, 2025)
        ]
        lines.append(f"|{salary:,}|{tax[0]:,}|{tax[1]:,}|{tax[0] - tax[1]:,}|")
    lines += [
        "",
        "Resident age 35 with no extra claims. The old regime is unchanged for these profiles. The ₹1,285,000 example exercises marginal relief above the new rebate threshold.",
        "",
        paired_model(cases),
        "",
    ]
    return lines
