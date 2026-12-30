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
|schema|rule|100.0%|0.00%|58,383|17.13|0.048|Missing agency|
|schema|stat|100.0%|0.00%|72,807|13.73|0.038|Missing agency|
|schema|hybrid|100.0%|0.00%|19,283|51.86|0.144|Missing agency|
|schema|Gemini|—|—|—|—|—|Pending|
|type|rule|100.0%|0.00%|60,488|16.53|0.046|Coordinate type differs from expected numeric type|
|type|stat|100.0%|0.00%|75,466|13.25|0.037|Coordinate type differs from expected numeric type|
|type|hybrid|100.0%|0.00%|19,742|50.65|0.141|Coordinate type differs from expected numeric type|
|type|Gemini|—|—|—|—|—|Pending|
|date|rule|100.0%|0.00%|60,978|16.40|0.046|Expected ISO date|
|date|stat|100.0%|0.00%|74,593|13.41|0.037|Expected ISO date|
|date|hybrid|100.0%|0.00%|19,938|50.15|0.139|Expected ISO date|
|date|Gemini|—|—|—|—|—|Pending|
|swap|rule|100.0%|0.00%|60,773|16.45|0.046|Outside NYC coordinate envelope|
|swap|stat|100.0%|0.00%|76,114|13.14|0.036|Coordinate over four standard deviations from training mean|
|swap|hybrid|100.0%|0.00%|19,976|50.06|0.139|Outside NYC coordinate envelope|
|swap|Gemini|—|—|—|—|—|Pending|
|exact|rule|100.0%|0.00%|58,516|17.09|0.047|Identical prior record with the same request key|
|exact|stat|100.0%|0.00%|75,134|13.31|0.037|Identical prior record with the same request key|
|exact|hybrid|100.0%|0.00%|19,993|50.02|0.139|Identical prior record with the same request key|
|exact|Gemini|—|—|—|—|—|Pending|
|near|rule|100.0%|0.00%|58,649|17.05|0.047|Repeated key with 92% matching fields|
|near|stat|100.0%|0.00%|72,937|13.71|0.038|Repeated key with 92% matching fields|
|near|hybrid|100.0%|0.00%|20,073|49.82|0.138|Repeated key with 92% matching fields|
|near|Gemini|—|—|—|—|—|Pending|
|nulls|rule|0.0%|0.00%|61,780|16.19|0.045|No alert|
|nulls|stat|100.0%|0.00%|76,603|13.05|0.036|NYPD missing descriptors 10/58|
|nulls|hybrid|100.0%|0.00%|20,475|48.84|0.136|NYPD missing descriptors 10/58|
|nulls|Gemini|—|—|—|—|—|Pending|
|chronology|rule|100.0%|0.00%|58,841|17.00|0.047|Duration -300.0s below floor|
|chronology|stat|100.0%|0.00%|76,737|13.03|0.036|Duration -300.0s below floor|
|chronology|hybrid|100.0%|0.00%|20,399|49.02|0.136|Duration -300.0s below floor|
|chronology|Gemini|—|—|—|—|—|Pending|
|zip|rule|96.4%|0.20%|58,713|17.03|0.047|Borough differs from ZIP prefix mapping|
|zip|stat|94.8%|0.20%|76,529|13.07|0.036|Unseen borough for incident_zip over 34 examples|
|zip|hybrid|99.6%|0.20%|20,104|49.74|0.138|Unseen borough for incident_zip over 34 examples|
|zip|Gemini|—|—|—|—|—|Pending|
|category|rule|39.6%|1.92%|59,691|16.75|0.047|Descriptor outside curated set|
|category|stat|88.0%|1.52%|75,871|13.18|0.037|Unseen descriptor for complaint_type over 741 examples|
|category|hybrid|100.0%|1.68%|20,075|49.81|0.138|Descriptor seen 145 times, only under other categories|
|category|Gemini|—|—|—|—|—|Pending|
|resolution|rule|70.0%|0.00%|59,974|16.67|0.046|Active status with completion language|
|resolution|stat|100.0%|0.00%|79,354|12.60|0.035|Unseen status in reference population|
|resolution|hybrid|100.0%|0.00%|21,303|46.94|0.130|Active status with completion language|
|resolution|Gemini|—|—|—|—|—|Pending|
|pii|rule|80.0%|0.00%|58,438|17.11|0.048|Possible contact details, value suppressed|
|pii|stat|100.0%|2.08%|75,911|13.17|0.037|Unseen token, review locally|
|pii|hybrid|100.0%|0.08%|20,044|49.89|0.139|Possible contact details, value suppressed|
|pii|Gemini|—|—|—|—|—|Pending|

Equal-weight mean hybrid recall across the eleven row-level patterns was 99.96%. On unchanged batches, 1.96% of rows received at least one alert. See the sensitivity table below before interpreting the fixed examples.

## Hybrid and capacity plan

Across 25 fault batches interleaved with 25 controls, 520/520 injected rows triggered the intended alert. 610/5,000 rows had any alert, including 49/2,500 controls. Whole-column loss contributes 300 changed rows. Throughput was 19,700 rows/s on AMD64, Python 3.11.9.

At that rate, 50 million rows take 42.3 worker-minutes, or 0.705 worker-hours/day plus ingestion, storage and retries. At an illustrative ₹10/worker-hour that is ₹7.05/day for checks. API cost remains ₹0. Average demand is 579 rows/s. This is a linear projection from memory, not a load test.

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

