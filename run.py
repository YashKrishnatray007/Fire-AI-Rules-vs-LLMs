"""Single command for both reports, regression checks and decision matrix."""

import argparse
import json
import platform
import statistics
import time
from pathlib import Path

from audit_report import audit_report
from budget_drill import change_report
from check import cases, official
from live import evaluate
from project_a.llm import annual_brief
from project_a.migration import check_changes
from project_a.parser import parse
from project_a.tax import COMPILED, HAND, ROOT, calculate, totals
from project_b.bench import KINDS, benchmark, data, mixed
from project_b.stress import stress


def write(name, lines):
    Path(name + ".md").write_text("\n".join(lines) + "\n", encoding="utf8")


def tax_report(model, online):
    lines = [
        "# A · Salary tax comparison",
        "",
        "An exact case requires both final amounts to match. Cases use an independent hinge-function oracle in integer paise. The official set covers 30 salaries per year across FY 2024–25 and 2025–26, resident under 60, no extra claims. The [department calculator](https://www.incometaxindia.gov.in/income-tax-calculator) takes net income. Its 120 observed liabilities in project_a/official.csv and project_a/official_2025.csv check tax after deductions.",
        "",
        "|Engine|FY start|Exact pairs|Official pairs|10 runs, distinct outputs|Median / p95 µs|API ₹/1k|Clause trace|",
        "|---|---|---|---|---|---|---|---|",
    ]
    lines[4:4] = [
        "A separate seeded differential test checks 5,000 mixed salary profiles against the reference formula in both regimes and both local engines. These synthetic checks exercise varying ages, rent, health premiums and income bands. Only the 60 recorded salary pairs have official comparisons.",
        "",
    ]
    changes = []
    for label, policy in [("Hand", HAND), ("Compiled", COMPILED)]:
        for y in (2024, 2025):
            rows = [r for r in cases if r["year"] == y]
            times = []
            exact = 0
            for r in rows:
                start = time.perf_counter_ns()
                result = calculate(r["input"], y, policy)
                times.append((time.perf_counter_ns() - start) / 1000)
                exact += totals(result) == r["expected"]
            refs = [r for r in official if r["year"] == y]
            checked = sum(
                totals(calculate(r["input"], y, policy)) == r["expected"] for r in refs
            )
            ref = f"{checked}/{len(refs)}" if refs else "—"
            repeats = {
                str(calculate(dict(salary=1325000, age=35), y, policy))
                for _ in range(10)
            }
            lines.append(
                f"|{label}|{y}|{exact}/{len(rows)}|{ref}|{len(repeats)}|{statistics.median(times):.1f} / {sorted(times)[int(0.95 * len(times))]:.1f}|0|Yes|"
            )
            assert exact == len(rows) and checked == len(refs) and len(repeats) == 1
    begin = time.perf_counter_ns()
    for year in (2024, 2025):
        text = annual_brief(year)
        assert f"{year} Finance" in text and f"{4049 - year} Finance" not in text
    changes.append(
        f"- Gemini prompt schedule selection and validation for both years took {(time.perf_counter_ns() - begin) / 1000:.1f} µs locally. The request-time results above list observed silent errors separately. No model call is included in this timing."
    )
    samples = (ROOT / "descriptions.txt").read_text(encoding="utf8").splitlines()
    asks = 0
    labels = json.loads((ROOT / "fields.json").read_text())
    exact_fields = 0
    for line in samples:
        value, text = line.split("|")
        out = parse(text)
        assert str(out.get("input", {}).get("salary", "?")) == value, (text, out)
        if value != "?":
            assert out["input"] == labels[exact_fields], (out, labels[exact_fields])
            exact_fields += 1
        asks += "question" in out
    assert exact_fields == len(labels)
    lines += [
        "",
        f"**Gemini at query time** ({model}). {online} API cost is zero only within free quota. A generated explanation is unverified. Pending calls have no measured accuracy, latency or cost.",
        "",
        f"Parser passed {len(samples)}/{len(samples)} salary-or-question labels, including {asks} clarification cases. All {exact_fields} complete descriptions also matched every expected field. The grammar favors asking over inference.",
        "",
        "Both local policies repeated FY 2024 and FY 2025 separately at gross ₹1,325,000, age 35, with no extra claims. The count is based on the complete trace. An exact tie means either regime costs the same. Local API charges exclude one-time authoring and compute.",
        "",
        "See [live experiments](GEMINI_LIVE.md) for the separate grouped evaluation across both years, per-request timing and error examples.",
        "",
        "## Budget change drill",
        "",
        *changes,
        "- Query model uses the FY field and versioned text in brief.txt. No human migration time was recorded for any path. The timings above measure activation and tests only. A stale rebate or slab still produces plausible answers. For a salary of ₹1,275,000 the new regime should reach zero in FY 2025.",
        "",
        *change_report(cases),
        "### Fault isolation",
        "",
        "Each row changes just one FY 2025 field in the explicit policy. The interpreter returned a number in every case. The regression suite caught the following silent errors. Timing covers restoring that field and rerunning the year. The three error counts overlap.",
        "",
        "|Injected policy error|Silent errors|Example gross ₹|Expected new ₹|Returned new ₹|Repair + replay ms|",
        "|---|---:|---:|---:|---:|---:|",
        *check_changes(HAND, [r for r in cases if r["year"] == 2025]),
        "",
        "## Design for 100,000 users",
        "",
        "Use the structured form and deterministic parser at intake. Echo every claim for confirmation. Route unrecognized phrases to clarifying questions. A future LLM could propose fields only after a blinded evaluation demonstrates better coverage. Keep raw salary text out of logs.",
        "",
        f"Use the hand-maintained rule table and pure evaluator for liability, comparison and trace. Both local variants matched all {len(cases)} fixtures and share the interpreter, so agreement alone cannot validate its logic. The compiled table remains a review aid. Horizontally scale stateless workers. Keep immutable policy versions, save the version with each result and replay historical cases against that version.",
        "",
        "For each Budget, diff statutory clauses and both tables, test each boundary on both sides, compare with the department calculator, then shadow-run and canary the new year. Block unknown years. Roll back the affected version if a trace fails reconciliation.",
    ]
    write("RESULTS_A", lines)
    return [
        f"|Text intake|Rule|{len(samples)} labels passed, {asks} clarifications. Narrow language coverage.|",
        f"|Tax and recommendation|Rule|{len(cases)} exact pairs and {len(official)} official pairs. No runtime model cost.|",
        "|Budget preparation|Hybrid|Compiled schedule tied hand accuracy. Keep human approval before deployment.|",
        "|Explanation|Rule|Both engines emit clause amounts, with a single distinct trace in ten runs.|",
    ]


def quality_report(model, online, counts, raw, trained, batches, matrix):
    results = {f: benchmark(trained, batches, f) for f in ("rule", "stat", "hybrid")}
    results["Gemini"] = online
    n = int(counts["count"])
    lines = [
        "# B · NYC 311 quality gate",
        "",
        f"Annual [NYC Open Data](https://data.cityofnewyork.us/d/erm2-nwe9) aggregates cover {n:,} requests created in 2023. The examples below come from the bundled 9,000-row extract. Missing values may be legitimate, including open cases.",
        "",
        "|Signal|Annual count|Example request ID|",
        "|---|---:|---|",
    ]
    for key in [
        "closed_date",
        "latitude",
        "descriptor",
        "incident_zip",
        "closed_missing",
        "reversed",
    ]:

        def match(r, key=key):
            if key == "reversed":
                return r.get("closed_date", "z") < r["created_date"]
            if key == "closed_missing":
                return r["status"] == "Closed" and not r.get("closed_date")
            return not r.get(key)

        sample = next((r["unique_key"] for r in raw if match(r)), "—")
        count = int(counts[key]) if key in counts else n - int(counts["count_" + key])
        lines.append(
            f"|{key if key in counts else 'Missing ' + key}|{count:,}|{sample}|"
        )
    lines += [
        "",
        "## Detection evidence",
        "",
        "The [live experiments](GEMINI_LIVE.md) compare the initial implicit row positions with explicit zero-based row IDs. The table below uses the indexed prompt.",
        "",
        "January–June first-day records train the baseline. July–December first-day rows were used for development. Final scoring uses 25 shuffled batches of 100 complete closed records from July–December mid-month windows. Early-hour sampling and complete-case filtering limit generalization. These are presumed clean. Rare valid cases can trigger alerts.",
        "",
        "Recall is the share of changed rows flagged for the right issue. False alarms use untouched batches and count flagged rows. Inject 10% per batch, except schema affects all rows. Throughput includes every check in the family on that fault workload, excluding I/O, injection and training. CPU cost is elapsed worker-seconds per million at measured speed. The rupee column applies an illustrative ₹10/hour to elapsed worker time, including network waits if live. Local API spend is zero.",
        "",
        f"{model} samples use 20 rows per issue at 20% injection and one shared clean control. Three independent dirty batches share each API request. Reported model throughput pools the three batches and one control, counting their combined request time once. Quota permitting, API spend is zero. A dash means no valid measurement. LLM samples are smaller and cannot establish superiority.",
        "",
        "|Fault|Method|Recall|False alarm|Rows/s|Seconds/M|Estimated ₹/M|Explanation example|",
        "|---|---|---:|---:|---:|---:|---:|---|",
    ]
    for k in KINDS:
        for f, table in results.items():
            if k not in table:
                lines.append(f"|{k}|{f}|—|—|—|—|—|Pending|")
                continue
            hit, fp, speed, example = table[k]
            example = example.replace("|", "/").replace(chr(10), " ")
            lines.append(
                f"|{k}|{f}|{hit:.1%}|{fp:.2%}|{speed:,.0f}|{1e6 / speed:.2f}|{1e6 / speed / 360:.3f}|{example or 'No alert'}|"
            )
        kind = {"nulls": "Statistical", "zip": "Hybrid", "category": "Statistical"}.get(
            k, "Rule"
        )
        h, f, *_ = results["hybrid"][k]
        r, s = [results[x][k] for x in ("rule", "stat")]
        matrix.append(
            f"|{k}|{kind}|Recall / false alarm {h:.1%} / {f:.2%}. Rule {r[0]:.1%} / {r[1]:.2%}, statistics {s[0]:.1%} / {s[1]:.2%}.|"
        )
    hits, total, alerts, clean, speed = mixed(trained, batches)
    non_schema = [results["hybrid"][k][0] for k in KINDS if k != "schema"]
    lines.extend(
        [
            "",
            f"Equal-weight mean hybrid recall across the eleven row-level patterns was {statistics.mean(non_schema):.2%}. On unchanged batches, {clean / 2500:.2%} of rows received at least one alert. See the sensitivity table below before interpreting the fixed examples.",
        ]
    )

    lines += [
        "",
        "## Hybrid and capacity plan",
        "",
        f"Across 25 fault batches interleaved with 25 controls, {hits}/{total} injected rows triggered the intended alert. {alerts}/5,000 rows had any alert, including {clean}/2,500 controls. Whole-column loss contributes 300 changed rows. Throughput was {speed:,.0f} rows/s on {platform.machine()}, Python {platform.python_version()}.",
        "",
        f"At that rate, 50 million rows take {50e6 / speed / 60:.1f} worker-minutes, or {50e6 / speed / 3600:.3f} worker-hours/day plus ingestion, storage and retries. At an illustrative ₹10/worker-hour that is ₹{50e6 / speed / 360:.2f}/day for checks. API cost remains ₹0. Average demand is {50e6 / 86400:.0f} rows/s. This is a linear projection from memory, not a load test.",
        "",
        "Partition by tenant and schema version. Validate required fields before casting. Quarantine broken schemas and impossible dates, suppress PII before logging, and consolidate null spikes into one agency incident. Keep a rolling request-key index across partitions for duplicates. Version ZIP mappings per customer and retrain pair frequencies only on accepted data.",
        "",
        "For 120 customers, isolate baselines and cap review queues per tenant. Route novel category pairs to review because legitimate rare descriptions create noise. A closed-only training set makes unseen status a poor semantic signal. Keep explicit contradiction rules and contextual name patterns. Sample missed cases as well as alerts, measure precision on human labels, and require evidence before adding paid review.",
    ]
    lines += [
        "",
        "The hybrid checks descriptor history in reverse. It asks whether the description has at least five examples and never appeared with this complaint. This trades some extra review for better recall on familiar descriptions. Both fixed descriptors are common, so this test is optimistic.",
        "",
    ] + stress(trained, batches)
    write("RESULTS_B", lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--snapshot",
        action="store_true",
        help="Replay only the published Gemini sample, without network access.",
    )
    mode.add_argument("--live", choices=["sample", "full", "b"], default="offline")
    args = parser.parse_args()
    import unittest

    if not __debug__:
        raise SystemExit("Run without -O so validation assertions are active.")
    suite = unittest.defaultTestLoader.discover(".", pattern="test_*.py")
    test_count = suite.countTestCases()
    if not unittest.TextTestRunner().run(suite).wasSuccessful():
        raise SystemExit(1)
    if args.snapshot:
        import gemini

        gemini.SNAPSHOT = json.loads(
            Path("GEMINI_SAMPLE.json").read_text(encoding="utf8")
        )
    info = data()
    from urllib.error import URLError

    interrupted = False
    try:
        model, a, b, coverage = evaluate(cases, info[-1], args.live)
    except (URLError, TimeoutError, RuntimeError, json.JSONDecodeError) as error:
        print(
            "Gemini evaluation interrupted.", str(error), "Using saved evidence only."
        )
        model, a, b, coverage = evaluate(cases, info[-1], "offline")
        interrupted = True
        a += " Live evaluation interrupted."
    matrix = [
        "# Decision matrix",
        "",
        "|Component|Production choice|Evidence|",
        "|---|---|---|",
    ]
    matrix += tax_report(model, a)
    matrix.append(
        f"|Query-time model|LLM (experiment)|Scored {coverage['cases']}/{len(cases)} tax inputs and {len(b)}/12 quality comparisons. No automatic production routing.|"
    )
    quality_report(model, b, *info, matrix)
    write(
        "DECISION_MATRIX",
        matrix
        + [
            "",
            "Prefer an explicit contract when scores tie. Statistical checks need tenant history. The ZIP union trades maintenance of prefix rules for wider coverage. Semantic and PII rules include contextual extensions in the hybrid. No unmeasured LLM advantage is assumed.",
        ],
    )
    audit_report(test_count, cases, official, model, coverage, b)
    print("Reports generated. Gemini:", a, "B measurements:", len(b))
    if interrupted:
        raise SystemExit(2)
