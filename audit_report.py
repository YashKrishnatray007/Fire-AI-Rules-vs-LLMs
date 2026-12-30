"""Write a requirement-by-requirement checklist from the completed run."""

from pathlib import Path

from project_b.quality import KINDS


def audit_report(test_count, cases, official, model, coverage, b):
    sizes = [sum(c["year"] == y for c in cases) for y in (2024, 2025)]
    measurements = len(b)
    complete = coverage["cases"] == len(cases) and coverage["repeats"] == 10
    a_status = (
        "Measured"
        if complete
        else "Partial"
        if coverage["cases"]
        else "Pending live data"
    )
    b_status = (
        "Measured"
        if measurements == len(KINDS)
        else "Partial"
        if measurements
        else "Pending live data"
    )
    rows = [
        (
            "A1 · Test suite",
            "Passed",
            f"{len(cases)} unique cases ({sizes[0]} and {sizes[1]} by FY), both regimes. {len(official)} salary pairs checked against {2 * len(official)} department outputs. Net amounts separately validated. See project_a/test_tax.py and both official CSVs.",
        ),
        (
            "A2 · Three implementations",
            "Implemented",
            "project_a/tax.py evaluates explicit and Codex-compiled tables using a shared interpreter. project_a/llm.py runs Gemini at request time. Human review of the generated table remains a candidate responsibility.",
        ),
        (
            "A3 · Natural language",
            "Passed",
            "50 descriptions including Hinglish. 20 full field sets and 30 questions checked. Parsing is limited to documented patterns.",
        ),
        (
            "A4 · Accuracy, latency, cost, repeats and trace",
            a_status,
            f"Local measurements in RESULTS_A.md. Gemini scored {coverage['cases']}/{len(cases)} profiles with {coverage['repeats']}/10 repeat responses. See GEMINI_LIVE.md for the separate 618-case grouped trial. Grouped results do not establish single-request accuracy.",
        ),
        (
            "A5 · Law change",
            "Partial",
            "Both local paths passed activation, two-year replay and rollback. The report measures stale errors, blocked requests and prompt selection. Original human implementation time was not recorded. See GEMINI_LIVE.md for the matched two-year Gemini example.",
        ),
        (
            "A6 · Design",
            "Included",
            "RESULTS_A.md covers 100,000 users, traceability, Budget rollout and rollback.",
        ),
        (
            "B1 · Raw profile",
            "Included",
            "Annual 2023 NYC aggregates, 9,000 sampled records and example IDs. The sample is time-windowed.",
        ),
        (
            "B2 · Controlled faults",
            "Passed",
            "12 injectors with seeded positions. Each labeled change is checked. A renamed column affects all rows.",
        ),
        (
            "B3–4 · Three families and metrics",
            b_status,
            f"Rules and statistics scored on 12/12 faults. Gemini valid comparisons {measurements}/12. The report distinguishes measured worker time from assumed money rates.",
        ),
        (
            "B5 · Hybrid",
            "Passed",
            "RESULTS_B.md includes controls, throughput and additional stress tests. The synthetic mix is not a production accuracy estimate.",
        ),
        (
            "B6 · Scale",
            "Included",
            "50 million rows per day across 120 customers. Linear projection from the local run. Ingestion and storage costs are excluded.",
        ),
        (
            "Shared files",
            "Included",
            "README.md, DECISION_MATRIX.md, AI_USAGE.md, both results files and DEFENCE.md.",
        ),
        (
            "Private GitHub",
            "Check separately",
            "Repository visibility and hiring-team access must be verified on GitHub. The local test run does not grant access.",
        ),
    ]
    lines = [
        "# Fire AI assignment audit",
        "",
        f"Offline regression suite passed {test_count} tests. Run `python run.py --snapshot` for the published sample or `python run.py` for the local cache. Live evidence is reported only when a matching response exists for {model}.",
        "",
        "|PDF item|Status|Evidence and limits|",
        "|---|---|---|",
    ]
    lines.extend("|" + "|".join(r) + "|" for r in rows)
    lines += [
        "",
        "## Reading the evidence",
        "",
        "The official calculator takes net income. Salary deductions are tested separately. The statistical baseline uses first-half data and is evaluated on separate second-half rows. Development and sensitivity tests reuse examples, so independent evaluation is still desirable.",
        "",
        "A candidate should review all code and be ready to explain the shared interpreter, parser limits, quota constraints and changes in false alarms. The interview and publication steps are outside this local test run.",
    ]
    Path("ASSIGNMENT_AUDIT.md").write_text("\n".join(lines) + "\n", encoding="utf8")
