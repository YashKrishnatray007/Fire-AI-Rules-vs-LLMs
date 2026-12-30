# Decision matrix

|Component|Production choice|Evidence|
|---|---|---|
|Text intake|Rule|50 labels passed, 30 clarifications. Narrow language coverage.|
|Tax and recommendation|Rule|618 exact pairs and 60 official pairs. No runtime model cost.|
|Budget preparation|Hybrid|Compiled schedule tied hand accuracy. Keep human approval before deployment.|
|Explanation|Rule|Both engines emit clause amounts, with a single distinct trace in ten runs.|
|Query-time model|LLM (experiment)|Scored 2/618 tax inputs and 12/12 quality comparisons. No automatic production routing.|
|schema|Rule|Recall / false alarm 100.0% / 0.00%. Rule 100.0% / 0.00%, statistics 100.0% / 0.00%.|
|type|Rule|Recall / false alarm 100.0% / 0.00%. Rule 100.0% / 0.00%, statistics 100.0% / 0.00%.|
|date|Rule|Recall / false alarm 100.0% / 0.00%. Rule 100.0% / 0.00%, statistics 100.0% / 0.00%.|
|swap|Rule|Recall / false alarm 100.0% / 0.00%. Rule 100.0% / 0.00%, statistics 100.0% / 0.00%.|
|exact|Rule|Recall / false alarm 100.0% / 0.00%. Rule 100.0% / 0.00%, statistics 100.0% / 0.00%.|
|near|Rule|Recall / false alarm 100.0% / 0.00%. Rule 100.0% / 0.00%, statistics 100.0% / 0.00%.|
|nulls|Statistical|Recall / false alarm 100.0% / 0.00%. Rule 0.0% / 0.00%, statistics 100.0% / 0.00%.|
|chronology|Rule|Recall / false alarm 100.0% / 0.00%. Rule 100.0% / 0.00%, statistics 100.0% / 0.00%.|
|zip|Hybrid|Recall / false alarm 99.6% / 0.20%. Rule 96.4% / 0.20%, statistics 94.8% / 0.20%.|
|category|Statistical|Recall / false alarm 100.0% / 1.68%. Rule 39.6% / 1.92%, statistics 88.0% / 1.52%.|
|resolution|Rule|Recall / false alarm 100.0% / 0.00%. Rule 70.0% / 0.00%, statistics 100.0% / 0.00%.|
|pii|Rule|Recall / false alarm 100.0% / 0.08%. Rule 80.0% / 0.00%, statistics 100.0% / 2.08%.|

Prefer an explicit contract when scores tie. Statistical checks need tenant history. The ZIP union trades maintenance of prefix rules for wider coverage. Semantic and PII rules include contextual extensions in the hybrid. No unmeasured LLM advantage is assumed.
