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

January–June first-day records train the baseline. July–December first-day rows were used for development. Final scoring uses 25 shuffled batches of 100 complete closed records from July–December mid-month windows. Early-hour sampling and complete-case filtering limit generalization. These are presumed clean. Rare valid cases can trigger alerts.

Recall is the share of changed rows flagged for the right issue. False alarms use untouched batches and count flagged rows. Inject 10% per batch, except schema affects all rows. Throughput includes every check in the family on that fault workload, excluding I/O, injection and training. CPU cost is elapsed worker-seconds per million at measured speed. The rupee column applies an illustrative ₹10/hour to elapsed worker time, including network waits if live. Local API spend is zero.

gemini-3.5-flash-lite samples use 20 rows per issue at 20% injection and one shared clean control. Three independent dirty batches share each API request. Reported model throughput pools the three batches and one control, counting their combined request time once. Quota permitting, API spend is zero. A dash means no valid measurement. LLM samples are smaller and cannot establish superiority.

|Fault|Method|Recall|False alarm|Rows/s|Seconds/M|Estimated ₹/M|Explanation example|
|---|---|---:|---:|---:|---:|---:|---|
|schema|rule|100.0%|0.00%|24,025|41.62|0.116|Missing agency|
|schema|stat|100.0%|0.00%|65,490|15.27|0.042|Missing agency|
|schema|hybrid|100.0%|0.00%|17,331|57.70|0.160|Missing agency|
|schema|Gemini|—|—|—|—|—|Pending|
|type|rule|100.0%|0.00%|28,605|34.96|0.097|Coordinate type differs from expected numeric type|
|type|stat|100.0%|0.00%|72,792|13.74|0.038|Coordinate type differs from expected numeric type|
|type|hybrid|100.0%|0.00%|17,520|57.08|0.159|Coordinate type differs from expected numeric type|
|type|Gemini|—|—|—|—|—|Pending|
|date|rule|100.0%|0.00%|26,088|38.33|0.106|Expected ISO date|
|date|stat|100.0%|0.00%|67,607|14.79|0.041|Expected ISO date|
|date|hybrid|100.0%|0.00%|18,132|55.15|0.153|Expected ISO date|
|date|Gemini|—|—|—|—|—|Pending|
|swap|rule|100.0%|0.00%|41,604|24.04|0.067|Outside NYC coordinate envelope|
|swap|stat|100.0%|0.00%|71,328|14.02|0.039|Coordinate over four standard deviations from training mean|
|swap|hybrid|100.0%|0.00%|18,316|54.60|0.152|Outside NYC coordinate envelope|
|swap|Gemini|—|—|—|—|—|Pending|
|exact|rule|100.0%|0.00%|34,864|28.68|0.080|Identical prior record with the same request key|
|exact|stat|100.0%|0.00%|65,465|15.28|0.042|Identical prior record with the same request key|
|exact|hybrid|100.0%|0.00%|18,238|54.83|0.152|Identical prior record with the same request key|
|exact|Gemini|—|—|—|—|—|Pending|
|near|rule|100.0%|0.00%|44,574|22.43|0.062|Repeated key with 92% matching fields|
|near|stat|100.0%|0.00%|69,075|14.48|0.040|Repeated key with 92% matching fields|
|near|hybrid|100.0%|0.00%|18,122|55.18|0.153|Repeated key with 92% matching fields|
|near|Gemini|—|—|—|—|—|Pending|
|nulls|rule|0.0%|0.00%|47,436|21.08|0.059|No alert|
|nulls|stat|100.0%|0.00%|67,350|14.85|0.041|NYPD missing descriptors 10/58|
|nulls|hybrid|100.0%|0.00%|18,386|54.39|0.151|NYPD missing descriptors 10/58|
|nulls|Gemini|—|—|—|—|—|Pending|
|chronology|rule|100.0%|0.00%|50,824|19.68|0.055|Duration -300.0s below floor|
|chronology|stat|100.0%|0.00%|69,197|14.45|0.040|Duration -300.0s below floor|
|chronology|hybrid|100.0%|0.00%|18,521|53.99|0.150|Duration -300.0s below floor|
|chronology|Gemini|—|—|—|—|—|Pending|
|zip|rule|96.4%|0.20%|55,039|18.17|0.050|Borough differs from ZIP prefix mapping|
|zip|stat|94.8%|0.20%|65,270|15.32|0.043|Unseen borough for incident_zip over 34 examples|
|zip|hybrid|99.6%|0.20%|17,854|56.01|0.156|Unseen borough for incident_zip over 34 examples|
|zip|Gemini|—|—|—|—|—|Pending|
|category|rule|39.6%|1.92%|49,624|20.15|0.056|Descriptor outside curated set|
|category|stat|88.0%|1.52%|69,013|14.49|0.040|Unseen descriptor for complaint_type over 741 examples|
|category|hybrid|100.0%|1.68%|18,072|55.33|0.154|Descriptor seen 145 times, only under other categories|
|category|Gemini|—|—|—|—|—|Pending|
|resolution|rule|70.0%|0.00%|51,056|19.59|0.054|Active status with completion language|
|resolution|stat|100.0%|0.00%|69,124|14.47|0.040|Unseen status in reference population|
|resolution|hybrid|100.0%|0.00%|14,968|66.81|0.186|Active status with completion language|
|resolution|Gemini|—|—|—|—|—|Pending|
|pii|rule|80.0%|0.00%|55,771|17.93|0.050|Possible contact details, value suppressed|
|pii|stat|100.0%|2.08%|71,255|14.03|0.039|Unseen token, review locally|
|pii|hybrid|100.0%|0.08%|17,813|56.14|0.156|Possible contact details, value suppressed|
|pii|Gemini|—|—|—|—|—|Pending|

Equal-weight mean hybrid recall across the eleven row-level patterns was 99.96%. On unchanged batches, 1.96% of rows received at least one alert. See the sensitivity table below before interpreting the fixed examples.

## Hybrid and capacity plan

Across 25 fault batches interleaved with 25 controls, 520/520 injected rows triggered the intended alert. 610/5,000 rows had any alert, including 49/2,500 controls. Whole-column loss contributes 300 changed rows. Throughput was 18,229 rows/s on AMD64, Python 3.11.9.

At that rate, 50 million rows take 45.7 worker-minutes, or 0.762 worker-hours/day plus ingestion, storage and retries. At an illustrative ₹10/worker-hour that is ₹7.62/day for checks. API cost remains ₹0. Average demand is 579 rows/s. This is a linear projection from memory, not a load test.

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

