# A · Salary tax comparison

An exact case requires both final amounts to match. Cases use an independent hinge-function oracle in integer paise. The official set covers 30 salaries per year across FY 2024–25 and 2025–26, resident under 60, no extra claims. The [department calculator](https://www.incometaxindia.gov.in/income-tax-calculator) takes net income. Its 120 observed liabilities in project_a/official.csv and project_a/official_2025.csv check tax after deductions.

A separate seeded differential test checks 5,000 mixed salary profiles against the reference formula in both regimes and both local engines. These synthetic checks exercise varying ages, rent, health premiums and income bands. Only the 60 recorded salary pairs have official comparisons.

|Engine|FY start|Exact pairs|Official pairs|10 runs, distinct outputs|Median / p95 µs|API ₹/1k|Clause trace|
|---|---|---|---|---|---|---|---|
|Hand|2024|309/309|30/30|1|47.6 / 111.1|0|Yes|
|Hand|2025|309/309|30/30|1|74.1 / 219.4|0|Yes|
|Compiled|2024|309/309|30/30|1|68.4 / 196.4|0|Yes|
|Compiled|2025|309/309|30/30|1|59.3 / 160.7|0|Yes|

**Gemini at query time** (gemini-3.5-flash-lite). Pending. Repeats 0/10, distinct valid pairs 0, invalid 0. API cost is zero only within free quota. A generated explanation is unverified. Pending calls have no measured accuracy, latency or cost.

Parser passed 50/50 salary-or-question labels, including 30 clarification cases. All 20 complete descriptions also matched every expected field. The grammar favors asking over inference.

Both local policies repeated FY 2024 and FY 2025 separately at gross ₹1,325,000, age 35, with no extra claims. The count is based on the complete trace. An exact tie means either regime costs the same. Local API charges exclude one-time authoring and compute.

## Budget change drill

- Gemini prompt schedule selection and validation for both years took 26.8 µs locally. The request-time results above list observed silent errors separately. No model call is included in this timing.
- Query model uses the FY field and versioned text in brief.txt. No human migration time was recorded for any path. The timings above measure activation and tests only. A stale rebate or slab still produces plausible answers. For a salary of ₹1,275,000 the new regime should reach zero in FY 2025.

### Activation and rollback

Start with only FY 2024 installed. Compare an accidental fallback against a missing schedule that stops the request. Activate FY 2025 and verify both years. Times are medians of five local runs. Silent errors and blocked requests use 309 FY 2025 cases.

|Path|Stale silent errors|Missing schedule blocked|Install µs|Two-year replay ms|Passed after change|
|---|---:|---:|---:|---:|---:|
|Hand|226|309|112.5|31.99|618/618|
|Compiled|226|309|358.3|32.88|618/618|

The hand path copies the approved table. The compiled path reloads JSON from disk. Both validate the replacement before activation and preserve the old schedule. Rolling back restored all FY 2024 cases. The install timings exclude policy authoring and model generation.

### Same salary before and after the Budget

|Gross INR|FY 2024 new tax|FY 2025 new tax|Reduction INR|
|---:|---:|---:|---:|
|775,000|0|0|0|
|1,275,000|83,200|0|83,200|
|1,285,000|85,280|10,400|74,880|
|1,800,000|215,800|150,800|65,000|
|5,125,000|1,289,600|1,175,200|114,400|

Resident age 35 with no extra claims. The old regime is unchanged for these profiles. The ₹1,285,000 example exercises marginal relief above the new rebate threshold.

No matched Gemini replies were available. Request latency and model errors are unmeasured.

### Fault isolation

Each row changes just one FY 2025 field in the explicit policy. The interpreter returned a number in every case. The regression suite caught the following silent errors. Timing covers restoring that field and rerunning the year. The three error counts overlap.

|Injected policy error|Silent errors|Example gross ₹|Expected new ₹|Returned new ₹|Repair + replay ms|
|---|---:|---:|---:|---:|---:|
|Prior-year slab schedule|178/309|1,850,000|161,200|231,400|15.08|
|Prior-year rebate|51/309|1,050,000|0|39,000|30.79|
|Wrong standard deduction|184/309|1,850,000|161,200|166,400|29.50|

## Design for 100,000 users

Use the structured form and deterministic parser at intake. Echo every claim for confirmation. Route unrecognized phrases to clarifying questions. A future LLM could propose fields only after a blinded evaluation demonstrates better coverage. Keep raw salary text out of logs.

Use the hand-maintained rule table and pure evaluator for liability, comparison and trace. Both local variants matched all 618 fixtures and share the interpreter, so agreement alone cannot validate its logic. The compiled table remains a review aid. Horizontally scale stateless workers. Keep immutable policy versions, save the version with each result and replay historical cases against that version.

For each Budget, diff statutory clauses and both tables, test each boundary on both sides, compare with the department calculator, then shadow-run and canary the new year. Block unknown years. Roll back the affected version if a trace fails reconciliation.
