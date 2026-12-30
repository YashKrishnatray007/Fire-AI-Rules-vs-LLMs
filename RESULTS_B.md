# B · NYC 311 quality gate

Annual [NYC Open Data](https://data.cityofnewyork.us/d/erm2-nwe9) aggregates cover 3,224,723 requests created in 2023. The examples below come from the bundled 9,000-row extract. Missing values may be legitimate, including open cases.

|Signal|Annual count|Example request ID|
|---|---:|---|
|Missing closed_date|59,849|56671329|
|Missing latitude|48,579|56418774|
|Missing descriptor|39,318|57193809|
|Missing incident_zip|38,520|56412433|
|closed_missing|20,251|58059812|
|reversed|4,313|59436693|

## Detection evidence

The [live experiments](GEMINI_LIVE.md) compare the initial implicit row positions with explicit zero-based row IDs. The table below uses the indexed prompt.

January–June first-day records train the baseline. July–December first-day rows were used for development. Final scoring uses 25 shuffled batches of 100 complete closed records from July–December mid-month windows. Early-hour sampling and complete-case filtering limit generalization. These are presumed clean. Rare valid cases can trigger alerts.

Recall is the share of changed rows flagged for the right issue. False alarms use untouched batches and count flagged rows. Inject 10% per batch, except schema affects all rows. Throughput includes every check in the family on that fault workload, excluding I/O, injection and training. CPU cost is elapsed worker-seconds per million at measured speed. The rupee column applies an illustrative ₹10/hour to elapsed worker time, including network waits if live. Local API spend is zero.

gemini-3.5-flash-lite samples use 20 rows per issue at 20% injection and one shared clean control. Three independent dirty batches share each API request. Reported model throughput pools the three batches and one control, counting their combined request time once. Quota permitting, API spend is zero. A dash means no valid measurement. LLM samples are smaller and cannot establish superiority.

|Fault|Method|Recall|False alarm|Rows/s|Seconds/M|Estimated ₹/M|Explanation example|
|---|---|---:|---:|---:|---:|---:|---|
|schema|rule|100.0%|0.00%|52,468|19.06|0.053|Missing agency|
|schema|stat|100.0%|0.00%|56,083|17.83|0.050|Missing agency|
|schema|hybrid|100.0%|0.00%|17,457|57.28|0.159|Missing agency|
|schema|Gemini|5.0%|0.00%|21|47184.69|131.069|Reason supplied|
|type|rule|100.0%|0.00%|55,077|18.16|0.050|Coordinate type differs from expected numeric type|
|type|stat|100.0%|0.00%|55,978|17.86|0.050|Coordinate type differs from expected numeric type|
|type|hybrid|100.0%|0.00%|17,847|56.03|0.156|Coordinate type differs from expected numeric type|
|type|Gemini|75.0%|0.00%|21|47184.69|131.069|Reason supplied|
|date|rule|100.0%|0.00%|53,669|18.63|0.052|Expected ISO date|
|date|stat|100.0%|0.00%|66,233|15.10|0.042|Expected ISO date|
|date|hybrid|100.0%|0.00%|16,768|59.64|0.166|Expected ISO date|
|date|Gemini|75.0%|0.00%|21|47184.69|131.069|Reason supplied|
|swap|rule|100.0%|0.00%|55,191|18.12|0.050|Outside NYC coordinate envelope|
|swap|stat|100.0%|0.00%|63,819|15.67|0.044|Coordinate over four standard deviations from training mean|
|swap|hybrid|100.0%|0.00%|17,675|56.58|0.157|Outside NYC coordinate envelope|
|swap|Gemini|100.0%|0.00%|21|47304.50|131.401|Reason supplied|
|exact|rule|100.0%|0.00%|54,347|18.40|0.051|Identical prior record with the same request key|
|exact|stat|100.0%|0.00%|64,296|15.55|0.043|Identical prior record with the same request key|
|exact|hybrid|100.0%|0.00%|17,531|57.04|0.158|Identical prior record with the same request key|
|exact|Gemini|100.0%|0.00%|21|47304.50|131.401|Reason supplied|
|near|rule|100.0%|0.00%|52,391|19.09|0.053|Repeated key with 92% matching fields|
|near|stat|100.0%|0.00%|66,222|15.10|0.042|Repeated key with 92% matching fields|
|near|hybrid|100.0%|0.00%|17,014|58.77|0.163|Repeated key with 92% matching fields|
|near|Gemini|100.0%|0.00%|21|47304.50|131.401|Reason supplied|
|nulls|rule|0.0%|0.00%|39,111|25.57|0.071|No alert|
|nulls|stat|100.0%|0.00%|68,160|14.67|0.041|NYPD missing descriptors 10/58|
|nulls|hybrid|100.0%|0.00%|18,110|55.22|0.153|NYPD missing descriptors 10/58|
|nulls|Gemini|0.0%|0.00%|5|188107.69|522.521|Reason supplied|
|chronology|rule|100.0%|0.00%|43,226|23.13|0.064|Duration -300.0s below floor|
|chronology|stat|100.0%|0.00%|64,028|15.62|0.043|Duration -300.0s below floor|
|chronology|hybrid|100.0%|0.00%|17,851|56.02|0.156|Duration -300.0s below floor|
|chronology|Gemini|75.0%|0.00%|5|188107.69|522.521|Reason supplied|
|zip|rule|96.4%|0.20%|52,439|19.07|0.053|Borough differs from ZIP prefix mapping|
|zip|stat|94.8%|0.20%|56,175|17.80|0.049|Unseen borough for incident_zip over 34 examples|
|zip|hybrid|99.6%|0.20%|17,361|57.60|0.160|Unseen borough for incident_zip over 34 examples|
|zip|Gemini|100.0%|0.00%|5|188107.69|522.521|Reason supplied|
|category|rule|39.6%|1.92%|55,113|18.14|0.050|Descriptor outside curated set|
|category|stat|88.0%|1.52%|70,096|14.27|0.040|Unseen descriptor for complaint_type over 741 examples|
|category|hybrid|100.0%|1.68%|12,963|77.14|0.214|Descriptor seen 145 times, only under other categories|
|category|Gemini|0.0%|0.00%|4|265167.06|736.575|Reason supplied|
|resolution|rule|70.0%|0.00%|57,268|17.46|0.049|Active status with completion language|
|resolution|stat|100.0%|0.00%|67,647|14.78|0.041|Unseen status in reference population|
|resolution|hybrid|100.0%|0.00%|18,818|53.14|0.148|Active status with completion language|
|resolution|Gemini|0.0%|0.00%|4|265167.06|736.575|Reason supplied|
|pii|rule|80.0%|0.00%|54,858|18.23|0.051|Possible contact details, value suppressed|
|pii|stat|100.0%|2.08%|68,928|14.51|0.040|Unseen token, review locally|
|pii|hybrid|100.0%|0.08%|17,739|56.37|0.157|Possible contact details, value suppressed|
|pii|Gemini|100.0%|0.00%|4|265167.06|736.575|Reason supplied|

Equal-weight mean hybrid recall across the eleven row-level patterns was 99.96%. On unchanged batches, 1.96% of rows received at least one alert. See the sensitivity table below before interpreting the fixed examples.

## Hybrid and capacity plan

Across 25 fault batches interleaved with 25 controls, 520/520 injected rows triggered the intended alert. 610/5,000 rows had any alert, including 49/2,500 controls. Whole-column loss contributes 300 changed rows. Throughput was 17,641 rows/s on AMD64, Python 3.11.9.

At that rate, 50 million rows take 47.2 worker-minutes, or 0.787 worker-hours/day plus ingestion, storage and retries. At an illustrative ₹10/worker-hour that is ₹7.87/day for checks. API cost remains ₹0. Average demand is 579 rows/s. This is a linear projection from memory, not a load test.

Partition by tenant and schema version. Validate required fields before casting. Quarantine broken schemas and impossible dates, suppress PII before logging, and consolidate null spikes into one agency incident. Keep a rolling request-key index across partitions for duplicates. Version ZIP mappings per customer and retrain pair frequencies only on accepted data.

For 120 customers, isolate baselines and cap review queues per tenant. Route novel category pairs to review because legitimate rare descriptions create noise. A closed-only training set makes unseen status a poor semantic signal. Keep explicit contradiction rules and contextual name patterns. Sample missed cases as well as alerts, measure precision on human labels, and require evidence before adding paid review.

The hybrid checks descriptor history in reverse. It asks whether the description has at least five examples and never appeared with this complaint. This trades some extra review for better recall on familiar descriptions. Both fixed descriptors are common, so this test is optimistic.

## Sensitivity checks

These tests reuse the evaluation batches and are exploratory. They measure sensitivity to new error patterns. They are not independent estimates of deployment accuracy.

|Fault pattern|Rate|Changed|Caught|Recall|Unchanged rows flagged|Precision proxy|
|---|---:|---:|---:|---:|---:|---:|
|category|1%|25|20|80.0%|41|32.8%|
|category|5%|125|99|79.2%|41|70.7%|
|category|20%|500|402|80.4%|38|91.4%|
|nulls|1%|25|0|0.0%|0|—|
|nulls|5%|125|125|100.0%|0|100.0%|
|nulls|20%|500|500|100.0%|0|100.0%|
|zip|1%|25|25|100.0%|5|83.3%|
|zip|5%|125|124|99.2%|5|96.1%|
|zip|20%|500|498|99.6%|4|99.2%|
|pii|1%|25|25|100.0%|2|92.6%|
|pii|5%|125|100|80.0%|2|98.0%|
|pii|20%|500|375|75.0%|2|99.5%|

The broader descriptor experiment borrows a different descriptor from a different category. Some substitutions can be valid. Precision treats unchanged rows as clean. Counts are proxies for operational triage. A single missing descriptor should rarely trigger a batch spike. Personal names without an attribution pattern can evade detection.

