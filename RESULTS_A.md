# A · Salary tax comparison

An exact case requires both final amounts to match. Cases use an independent hinge-function oracle in integer paise. The official set covers 30 salaries per year across FY 2024–25 and 2025–26, resident under 60, no extra claims. The [department calculator](https://www.incometaxindia.gov.in/income-tax-calculator) takes net income. Its 120 observed liabilities in project_a/official.csv and project_a/official_2025.csv check tax after deductions.

A separate seeded differential test checks 5,000 mixed salary profiles against the reference formula in both regimes and both local engines. These synthetic checks exercise varying ages, rent, health premiums and income bands. Only the 60 recorded salary pairs have official comparisons.

|Engine|FY start|Exact pairs|Official pairs|10 runs, distinct outputs|Median / p95 µs|API ₹/1k|Clause trace|
|---|---|---|---|---|---|---|---|
|Hand|2024|309/309|30/30|1|33.4 / 81.1|0|Yes|
|Hand|2025|309/309|30/30|1|33.3 / 86.3|0|Yes|
|Compiled|2024|309/309|30/30|1|36.2 / 112.9|0|Yes|
|Compiled|2025|309/309|30/30|1|33.4 / 85.1|0|Yes|

**Gemini at query time** (gemini-3.5-flash-lite). 0/2 exact pairs, mean 2804.8 ms, 2 breakdowns supplied, FY 2024 silent errors 1/1, invalid 0, FY 2025 silent errors 1/1, invalid 0. Repeats 10/10, distinct valid pairs 6, invalid 0. FY 2025 gross 1,325,000, age 35, old/new pairs [[203130, 104000], [205920, 104000], [20800, 18200], [203130, 109200], [210600, 104000], [210600, 104000], [210600, 104000], [21060, 10400], [210600, 104000], [210600, 104000]]. API cost is zero only within free quota. A generated explanation is unverified. Pending calls have no measured accuracy, latency or cost.

Parser passed 50/50 salary-or-question labels, including 30 clarification cases. All 20 complete descriptions also matched every expected field. The grammar favors asking over inference.

Both local policies repeated FY 2024 and FY 2025 separately at gross ₹1,325,000, age 35, with no extra claims. The count is based on the complete trace. An exact tie means either regime costs the same. Local API charges exclude one-time authoring and compute.

See [live experiments](GEMINI_LIVE.md) for the separate grouped evaluation across both years, per-request timing and error examples.

## Budget change drill

- Gemini prompt schedule selection and validation for both years took 48.7 µs locally. The request-time results above list observed silent errors separately. No model call is included in this timing.
- Query model uses the FY field and versioned text in brief.txt. No human migration time was recorded for any path. The timings above measure activation and tests only. A stale rebate or slab still produces plausible answers. For a salary of ₹1,275,000 the new regime should reach zero in FY 2025.

### Activation and rollback

Start with only FY 2024 installed. Compare an accidental fallback against a missing schedule that stops the request. Activate FY 2025 and verify both years. Times are medians of five local runs. Silent errors and blocked requests use 309 FY 2025 cases.

|Path|Stale silent errors|Missing schedule blocked|Install µs|Two-year replay ms|Passed after change|
|---|---:|---:|---:|---:|---:|
|Hand|226|309|49.9|26.70|618/618|
|Compiled|226|309|467.7|27.23|618/618|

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

Gemini returned paired replies for 1 identical profiles. Using the FY 2024 reply for FY 2025 produced 1 silent errors. After selecting the FY 2025 prompt, 1 silent errors remained. 0 pairs included invalid answers. Median FY 2025 response time was 1521.9 ms.

### Fault isolation

Each row changes just one FY 2025 field in the explicit policy. The interpreter returned a number in every case. The regression suite caught the following silent errors. Timing covers restoring that field and rerunning the year. The three error counts overlap.

|Injected policy error|Silent errors|Example gross ₹|Expected new ₹|Returned new ₹|Repair + replay ms|
|---|---:|---:|---:|---:|---:|
|Prior-year slab schedule|178/309|1,850,000|161,200|231,400|15.30|
|Prior-year rebate|51/309|1,050,000|0|39,000|12.81|
|Wrong standard deduction|184/309|1,850,000|161,200|166,400|14.49|

## Design for 100,000 users

Use the structured form and deterministic parser at intake. Echo every claim for confirmation. Route unrecognized phrases to clarifying questions. A future LLM could propose fields only after a blinded evaluation demonstrates better coverage. Keep raw salary text out of logs.

Use the hand-maintained rule table and pure evaluator for liability, comparison and trace. Both local variants matched all 618 fixtures and share the interpreter, so agreement alone cannot validate its logic. The compiled table remains a review aid. Horizontally scale stateless workers. Keep immutable policy versions, save the version with each result and replay historical cases against that version.

For each Budget, diff statutory clauses and both tables, test each boundary on both sides, compare with the department calculator, then shadow-run and canary the new year. Block unknown years. Roll back the affected version if a trace fails reconciliation.
