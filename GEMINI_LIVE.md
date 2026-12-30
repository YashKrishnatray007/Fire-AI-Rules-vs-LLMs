# Live Gemini experiments

Model `gemini-3.5-flash-lite` at temperature zero on an unbilled free-tier project. API fees were ₹0 within quota. This does not establish a paid rate or the availability of 1,000 free calls in one day. Latency excludes deliberate pacing. Server errors required retries, so successful response times understate the full elapsed run.

## A · One taxpayer per request

Resident aged 35, gross salary ₹1,275,000 and no additional claims. Only the applicable year's rules and taxpayer input were sent. Both answers included a breakdown. A trace still needs arithmetic verification.

|FY start|Expected old / new (₹)|Gemini old / new (₹)|Latency (ms)|
|---|---:|---:|---:|
|2024|187,200 / 83,200|192,400 / 85,800|4,088|
|2025|187,200 / 0|197,600 / 85,800|1,522|

The FY 2025 taxable salary is ₹1,200,000 after the ₹75,000 standard deduction. Slab tax of ₹60,000 is fully offset by the rebate. Gemini returned the same ₹85,800 new-regime amount in both years. An unchanged numeric answer would have concealed the law change.

Ten separate FY 2025 requests for ₹1,325,000 produced **6 distinct pairs**. The reference was ₹202,800 / ₹52,000. Exact matches were 0/10. Median response time was 3.93 s. See [individual outcomes](RESULTS_A.md).

## A · Grouped coverage

All 618 fixtures were sent in 32 separate requests with up to 20 records from one fiscal year per prompt. Each record had its own ID. Expected amounts were withheld. Median request time was 4.89 s. Shared context and a totals-only format make this a separate experiment from the individual calls.

|FY start|Profiles|Both amounts exact|Old exact|New exact|Silent errors|Invalid or missing|
|---|---:|---:|---:|---:|---:|---:|
|2024|309|38 (12.3%)|39|69|271|0|
|2025|309|45 (14.6%)|46|89|263|1|
|Total|618|83 (13.4%)|85|158|534|1|

Fixture 533 returned an uppercase Old field instead of the required lowercase old. The strict parser rejected it. Even with case normalization, both returned amounts would have been wrong.

Use deterministic rules for payable amounts. A correct regime recommendation can still hide incorrect rupee totals. [Row-by-row evidence](GEMINI_BATCH.csv) uses zero-based fixture indices. Each request duration appears on every row in that request and is counted once.

## B · Data quality

The initial array prompt returned index 20 for schema, near-duplicate and PII checks on 20-row batches. Those three comparisons failed validation. The revised prompt used explicit IDs from 0 to 19 for every row. All five calls were repeated with the revised format, including the clean control. This is a development rerun on the same rows.

All 12 checks produced valid comparisons. Mean recall across checks was 60.8%. The model missed every injected instance of nulls, category, resolution. One small control cannot establish a production false-alarm rate. Keep hard constraints in rules and review ambiguous semantic alerts separately. See [per-check scores](RESULTS_B.md).

## Verification

Run `python -B run.py --snapshot` and `python -B live_report.py` with the default model. Neither command makes network requests. The [sample](GEMINI_SAMPLE.json) retains numeric responses, trace-presence flags and batch indices. It omits credentials, input records and free-text explanations. Recalculation checks consistency with the saved data, not independent authentication of the provider.
