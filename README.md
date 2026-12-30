# Fire AI take-home · Rules vs LLMs

Two Python projects with a local demo and a reproducible offline benchmark. Python 3.10+ with the standard library is enough. The bundled reports were produced on Windows with Python 3.11.

[Live Gemini results](GEMINI_LIVE.md) · [PDF requirement audit](ASSIGNMENT_AUDIT.md) · [Salary results](RESULTS_A.md) · [Data quality results](RESULTS_B.md) · [Decision matrix](DECISION_MATRIX.md)

## Live findings

Both local policies matched all 618 fixtures. Gemini returned both tax amounts exactly for 83 of 618 grouped inputs. A separate single-profile test returned six distinct pairs in ten requests. On the 12 data quality checks, Gemini averaged 60.8% recall in the indexed sample. See [experiment design and limitations](GEMINI_LIVE.md) before comparing results.

## First three minutes

1. Start **Start_demo.cmd**. Try **Old wins**, **Rebate**, **Hinglish** and **Missing age**. The calculation table reconciles both regimes and the expandable rows show the input interpretation. Export JSON includes salary details. Keep it private.
2. Switch to **Data quality**. Change the batch and rate. Read the hybrid review queue to distinguish missed faults from control alerts. In **Audit CSV** download the sample and select it for upload. The chronology check should flag five reversed dates. The file stays on the loopback server in memory. The export contains alert positions and reasons. It omits raw fields.
3. Run **Verify_projects.cmd** for offline regression tests and reports. The optional **Gemini_sample.cmd** prompts for a local key with hidden input. It requires a separate explicit RUN confirmation before any external request.

## Reproduce the Budget change

Run `python -B -m unittest test_budget -v` for six focused checks. The [Budget drill](RESULTS_A.md#budget-change-drill) compares using stale rules with stopping when a schedule is missing. It times activation and replay, then checks the previous year after rollback. Gemini comparisons require matched replies for the same profile across both years.

## Run from the repository root

```powershell
python -B run.py --snapshot
python -B live_report.py
```

The first command replays the 17 sanitized Gemini sample responses by model, tag and prompt hash. The second checks the 618 grouped outcomes against the fixtures and rebuilds the live report. Running `python run.py` without the snapshot flag uses only your own local cache and can overwrite the sample metrics with pending entries on a fresh checkout.

The runner executes the regression tests, checks the salary fixtures and 50 language examples, scores all 12 fault families and regenerates [A](RESULTS_A.md), [B](RESULTS_B.md) and the [decision matrix](DECISION_MATRIX.md). Timings vary by machine and CPU load. Keep assertions enabled. No downloads, keys or package installs are needed for this command.

**Interactive demo** — double-click Start_demo.cmd on Windows or run `python demo.py`. Use the URL printed in the console. The default is http://127.0.0.1:8765 and the server selects another port if busy. Stop with Ctrl+C. Try switching the year, deleting the age, or comparing complaint mismatches and duplicates. The demo uses local engines only.

## A · Resident salary

```powershell
python -m project_a.service 2025 "Salary 15 LPA age 32 no claims"
python -m project_a.service 2024 "Saalana salary 11 lakh umar 38 basic 6L HRA 2L kiraya 1L non-metro bas itna" --engine compiled
```

The first argument is the year the FY starts. Supply a complete annual description or pass JSON as the second argument. A question means the calculation was withheld. For example, use this structured input with project_a.tax.calculate as a Python dictionary.

```json
{"salary":1800000,"age":32,"basic":800000,"hra":300000,"rent":240000,"metro":true,"c":150000,"nps":50000,"health":25000,"parents":45000,"senior":true,"interest":100000}
```

- Amounts are whole INR. Salary includes HRA. Basic means the qualifying Rule 2A salary, including eligible DA and turnover commission. Annual HRA assumes a constant rent and employment period. Metro means Delhi, Mumbai, Kolkata or Chennai.
- Enter eligible amounts only. Use c for the 80C basket, nps for additional non-overlapping 80CCD(1B), health and parents for qualifying premiums, senior for a covered senior parent, and interest for an eligible self-occupied acquisition or construction loan with the ₹2 lakh ceiling. Age determines the self premium cap. Omitted structured claims are zero. This prototype does not adjudicate evidence, changing tenancies, special-rate income or mixed-age spouse eligibility.
- tax.py contains the explicit table and common interpreter. compiled.json is the Codex-generated policy derived from brief.txt. It encodes slabs, standard deductions, caps, rebates, surcharge and cess. HRA formulas, age branches, rounding and marginal relief are interpreter primitives. The two paths share arithmetic. fixtures.py uses a different formula to freeze cases.json. Regenerate that file only when intentionally changing the oracle.
- official.csv and official_2025.csv record the [Income Tax Department calculator](https://www.incometaxindia.gov.in/income-tax-calculator) under the 1961 Act, AY 2025–26 and AY 2026–27 respectively, individual, resident, under 60. Enter old_net with opt-out Yes and new_net with opt-out No. Compare total liabilities to old and new. These observations do not validate the gross-to-net conversion.
- Sources include the [Finance (No. 2) Act 2024 amendment to section 115BAC](https://wmstatic-prd.incometaxindia.gov.in/web/guest/w/section-37-113), [department guidance for FY 2025–26 under Finance Act 2025](https://www.incometax.gov.in/iec/foportal/help/individual/return-applicable-1), [employee exemptions](https://wmstatic-prd.incometaxindia.gov.in/documents/20117/42998/Employees-Benefits-allowable_2026-05-22_04-58-13_7dd215_en.pdf/bc61bae9-7c2c-2c12-e8c9-75ee0f29c05c) and [AY 2025–26 validation rules](https://www.incometax.gov.in/iec/foportal/sites/default/files/2025-07/CBDT_e-filing_ITR-3_Validation%20Rules_V1.0_AY%2025-26.pdf). See brief.txt for the section map.

## B · Quality checks

The [NYC 311 dataset](https://data.cityofnewyork.us/d/erm2-nwe9) is filtered on local created_date from 1 January 2023 inclusive to 1 January 2024 exclusive. project_b/snapshot.py contains the exact queries. The gzip file stores annual aggregate responses and 18 ordered slices of 500 records. `python -m project_b.snapshot` explicitly refreshes the file and can change the results as records are corrected.

Use project_b.quality.inject(batch, kind, rate, seed) to obtain a new list and changed indices. Duplicate rates are limited to half a batch so earlier originals survive. Null spikes target the largest agency. Schema renames apply to the whole batch. Coordinates become floats during normalization. The detectors return a check → row index → reason mapping. Statistical checks include empirical type and date patterns, a coordinate z-score, key similarity, agency-specific binomial bounds and conditional category frequencies. Unseen words are a deliberately weak PII baseline. Unknown names can still escape contextual rules. Treat alerts as triage signals.

### CSV contract and robustness

The CSV adapter expects the twelve UTF-8 headers in project_b/snapshot.py. It parses coordinates into finite floats, while the injection experiment uses already typed records. CSV cannot preserve an original numeric-versus-string distinction. Dates use ISO timestamps. Open requests can lack a close time. Duplicate keys are evaluated within each file. Missing headers stop the audit. The interactive queue shows the first 200 alerts and the JSON download includes the full queue.

The benchmark compares fixed injections with additional tests at 1%, 5% and 20% in project_b/stress.py. Those tests reuse the same batches and vary substitutions. A flag on an unchanged row is a proxy for a false alarm. No human-labeled precision claim is made.

## Live Gemini evaluation

### Windows quick start

1. Open [AI Studio API keys](https://aistudio.google.com/api-keys) and create a dedicated key for an unbilled free-tier project.
2. Double-click **Gemini_sample.cmd** and type **RUN**. Paste the key at the hidden prompt and press Enter. Type **SAVE** for Windows user encryption or press Enter for one session. Accept the default model with Enter.
3. Check RESULTS_A.md and RESULTS_B.md for coverage. Run the same launcher again to resume after a quota limit.

The launcher checks GEMINI_API_KEY first, then the Windows DPAPI file at `%LOCALAPPDATA%\FireAI-Yash\gemini.dpapi`. Delete that file to forget the local key. Revoke the key in AI Studio to invalidate it. Other programs running as your Windows user can also decrypt this file. The run.py and gemini.py command-line entry points read the key from the environment only.

### Grouped coverage

Use `python -B gemini_batch.py --live` for a new grouped tax run with a free-tier key. It reads GEMINI_API_KEY or the saved Windows credential. Up to 32 grouped calls plus any transient retries send synthetic cases only. It writes GEMINI_BATCH.csv. Use a separate checkout to keep the submitted evidence intact. The grouped trial requests totals only and is scored separately from single-user requests.

### Command line

See the current results files for actual Gemini coverage. The project contains a real REST adapter, an optional policy compiler and replay logic. Use a free-tier project with billing disabled. The default model is gemini-3.5-flash-lite. See [Google AI Studio pricing](https://aistudio.google.com/docs/pricing#gemini-3.5-flash-lite) before use. Set GEMINI_API_KEY in your environment outside the repository and GEMINI_MODEL to an available free-tier model if needed. Never commit a key. Only opt in if sending the synthetic tax cases and projected public NYC data to Gemini is acceptable.

```powershell
python run.py --live sample
python run.py --live full
```

Sample requests 10 independent repeats, two tax cases and 13 batch reviews in five API requests (17 requests total). Full covers all fixtures, repeats and the same batch reviews. Use `--live b` for B alone. The default pause is 15 seconds per new call, configurable via GEMINI_INTERVAL. Quotas can require multiple days. Completed benchmark answers and usage are cached under evidence/. Re-run after a quota error to resume. Run the offline command to summarize partial evidence. Review and sanitize cached responses before sharing them with a reviewer. The CLI option --engine gemini sends the supplied structured case externally and does not cache it. Offline tests simulate the HTTP envelope and replay path only. Retain the same GEMINI_MODEL when replaying custom-model results.

Run `python gemini.py` to request a separate candidate.json. Inspect the diff against project_a/compiled.json before adopting any change. No generated Python is executed. Before submission review [AI usage](AI_USAGE.md) and the [defence guide](DEFENCE.md).
