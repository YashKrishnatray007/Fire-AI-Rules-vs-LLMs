"""Reconcile published numeric evidence without an API key or a network connection."""

import csv
import json
from pathlib import Path
from statistics import mean, median

import gemini
from check import cases
from gemini_batch import batches
from live import evaluate, read_pair
from project_b.bench import data


def grouped():
    with Path("GEMINI_BATCH.csv").open(encoding="utf8", newline="") as f:
        records = list(csv.DictReader(f))
    plan = {i: tag for tag, _, block in batches() for i, _ in block}
    seen = set()
    times = {}
    rows = []
    for row in records:
        i = int(row["fixture_index"])
        assert i in plan and i not in seen
        seen.add(i)
        tag = row["request"]
        ms = int(row["request_ms"])
        assert tag == plan[i] and ms > 0 and times.setdefault(tag, ms) == ms
        r = cases[i]
        assert int(row["fy"]) == r["year"]
        assert [int(row["expected_old"]), int(row["expected_new"])] == r["expected"]
        answers = [row["gemini_old"], row["gemini_new"]]
        pair = None if answers == ["", ""] else list(map(int, answers))
        assert pair is None or min(pair) >= 0
        rows.append((r["year"], pair, r["expected"]))
    assert seen == set(range(len(cases)))
    return rows, times


def generate():
    rows, times = grouped()
    gemini.SNAPSHOT = json.loads(Path("GEMINI_SAMPLE.json").read_text())
    replies = {r["tag"]: r for r in gemini.SNAPSHOT.values()}
    assert len(replies) == 17 and all(
        r["model"] == gemini.MODEL for r in replies.values()
    )
    model, _, scores, coverage = evaluate(cases, data()[-1], "offline")
    assert coverage == {"cases": 2, "repeats": 10} and len(scores) == 12
    repeats = [replies["repeat" + str(i)] for i in range(10)]
    pairs = [tuple(read_pair(r["answer"])) for r in repeats]
    target = next(
        r for r in cases if r["year"] == 2025 and r["input"]["salary"] == 1325000
    )
    expected = tuple(target["expected"])
    lines = [
        "# Live Gemini experiments",
        "",
        f"Model `{model}` at temperature zero on an unbilled free-tier project. API fees were ₹0 within quota. This does not establish a paid rate or the availability of 1,000 free calls in one day. Latency excludes deliberate pacing. Server errors required retries, so successful response times understate the full elapsed run.",
        "",
        "## A · One taxpayer per request",
        "",
        "Resident aged 35, gross salary ₹1,275,000 and no additional claims. Only the applicable year's rules and taxpayer input were sent. Both answers included a breakdown. A trace still needs arithmetic verification.",
        "",
        "|FY start|Expected old / new (₹)|Gemini old / new (₹)|Latency (ms)|",
        "|---|---:|---:|---:|",
    ]
    for i, r in enumerate(
        sorted(cases, key=lambda r: (abs(r["input"]["salary"] - 1275000), r["year"]))[
            :2
        ]
    ):
        item = replies[f"case{i}"]
        a, b = read_pair(item["answer"])
        x, y = r["expected"]
        lines.append(
            f"|{r['year']}|{x:,} / {y:,}|{a:,} / {b:,}|{item['seconds'] * 1000:,.0f}|"
        )
    lines += [
        "",
        "The FY 2025 taxable salary is ₹1,200,000 after the ₹75,000 standard deduction. Slab tax of ₹60,000 is fully offset by the rebate. Gemini returned the same ₹85,800 new-regime amount in both years. An unchanged numeric answer would have concealed the law change.",
        "",
        f"Ten separate FY 2025 requests for ₹1,325,000 produced **{len(set(pairs))} distinct pairs**. The reference was ₹{expected[0]:,} / ₹{expected[1]:,}. Exact matches were {pairs.count(expected)}/10. Median response time was {median(r['seconds'] for r in repeats):.2f} s. See [individual outcomes](RESULTS_A.md).",
        "",
        "## A · Grouped coverage",
        "",
        f"All {len(rows)} fixtures were sent in {len(times)} separate requests with up to 20 records from one fiscal year per prompt. Each record had its own ID. Expected amounts were withheld. Median request time was {median(times.values()) / 1000:.2f} s. Shared context and a totals-only format make this a separate experiment from the individual calls.",
        "",
        "|FY start|Profiles|Both amounts exact|Old exact|New exact|Silent errors|Invalid or missing|",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for year in [2024, 2025, None]:
        group = [(p, e) for y, p, e in rows if year is None or year == y]
        valid = [(p, e) for p, e in group if p is not None]
        exact = sum(p == e for p, e in valid)
        old, new = [sum(p[i] == e[i] for p, e in valid) for i in range(2)]
        lines.append(
            f"|{year or 'Total'}|{len(group)}|{exact} ({exact / len(group):.1%})|{old}|{new}|{len(valid) - exact}|{len(group) - len(valid)}|"
        )
    lines += [
        "",
        "Fixture 533 returned an uppercase Old field instead of the required lowercase old. The strict parser rejected it. Even with case normalization, both returned amounts would have been wrong.",
        "",
        "Use deterministic rules for payable amounts. A correct regime recommendation can still hide incorrect rupee totals. [Row-by-row evidence](GEMINI_BATCH.csv) uses zero-based fixture indices. Each request duration appears on every row in that request and is counted once.",
        "",
        "## B · Data quality",
        "",
        "The initial array prompt returned index 20 for schema, near-duplicate and PII checks on 20-row batches. Those three comparisons failed validation. The revised prompt used explicit IDs from 0 to 19 for every row. All five calls were repeated with the revised format, including the clean control. This is a development rerun on the same rows.",
        "",
        f"All {len(scores)} checks produced valid comparisons. Mean recall across checks was {mean(v[0] for v in scores.values()):.1%}. The model missed every injected instance of {', '.join(k for k, v in scores.items() if v[0] == 0)}. One small control cannot establish a production false-alarm rate. Keep hard constraints in rules and review ambiguous semantic alerts separately. See [per-check scores](RESULTS_B.md).",
        "",
        "## Verification",
        "",
        "Run `python -B run.py --snapshot` and `python -B live_report.py` with the default model. Neither command makes network requests. The [sample](GEMINI_SAMPLE.json) retains numeric responses, trace-presence flags and batch indices. It omits credentials, input records and free-text explanations. Recalculation checks consistency with the saved data, not independent authentication of the provider.",
    ]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to validate the evidence.")
    Path("GEMINI_LIVE.md").write_text(generate(), encoding="utf8")
