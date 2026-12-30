"""Benchmark truly independent Gemini requests. Offline mode only reads saved replies."""

from statistics import mean

from gemini import MODEL
from project_a.llm import query
from project_b.llm import review
from project_b.quality import KINDS, inject


def score_groups(groups, clean):
    scores = {}
    if not clean or not isinstance(clean["answer"], dict):
        return scores
    for response, labels in groups:
        if not response or not isinstance(response["answer"], dict):
            continue
        for index, (k, ids) in enumerate(labels):
            try:
                answer = response["answer"][str(index)]
                pairs = [answer[k], clean["answer"]["0"][k]]
                if any(
                    not isinstance(group, list) or any(type(v) != int for v in group)
                    for group in pairs
                ):
                    continue
                found, fp = map(set, pairs)
                if not (found | fp) <= set(range(20)):
                    continue
                # Review the three dirty batches together and one clean batch separately.
                elapsed = response["seconds"] + clean["seconds"]
                scores[k] = (
                    len(found & ids) / len(ids),
                    len(fp) / 20,
                    20 * (1 + len(labels)) / elapsed,
                    "Reason supplied"
                    if answer.get("reasons")
                    else "No reason supplied",
                )
            except (TypeError, KeyError, ZeroDivisionError):
                continue
    return scores


def evaluate(cases, batches, mode):
    online = mode in ("sample", "full")
    # Prioritize both years, every detector, then independent repeats before the long run.
    ordered = sorted(
        cases, key=lambda r: (abs(r["input"]["salary"] - 1275000), r["year"])
    )
    results = []

    def trial(i, r):
        item = query(
            r["input"], r["year"], "case" + str(i), online and (i < 2 or mode == "full")
        )
        if item:
            answer = item["answer"]
            pair = read_pair(answer)
            traced = isinstance(answer, dict) and bool(answer.get("breakdown"))
            results.append(
                (
                    pair == r["expected"],
                    item["seconds"],
                    r["year"],
                    pair is not None,
                    traced,
                )
            )

    for i in range(2):
        trial(i, ordered[i])
    clean = review({"0": batches[0][:20]}, "clean", mode != "offline")
    groups = []
    for start in range(0, len(KINDS), 3):
        labels = []
        block = {}
        for j, k in enumerate(KINDS[start : start + 3]):
            rows, ids = inject(batches[start + j][:20], k, 0.2, start + j)
            block[str(j)] = rows
            labels.append((k, ids))
        groups.append((review(block, "group" + str(start), mode != "offline"), labels))
    b = score_groups(groups, clean)
    target = next(
        r for r in cases if r["year"] == 2025 and r["input"]["salary"] == 1325000
    )
    repeated = []
    for i in range(10):
        item = query(target["input"], 2025, "repeat" + str(i), online)
        if item:
            repeated.append(read_pair(item["answer"]))
    for i, r in enumerate(ordered[2:], 2):
        trial(i, r)
    a = "Pending"
    if results:
        a = f"{sum(x[0] for x in results)}/{len(results)} exact pairs, mean {mean(x[1] for x in results) * 1000:.1f} ms, {sum(x[4] for x in results)} breakdowns supplied"
        for year in (2024, 2025):
            group = [x for x in results if x[2] == year]
            if group:
                a += f", FY {year} silent errors {sum(x[3] and not x[0] for x in group)}/{len(group)}, invalid {sum(not x[3] for x in group)}"
    a += f". Repeats {len(repeated)}/10, distinct valid pairs {len(set(map(str, filter(None, repeated))))}, invalid {repeated.count(None)}."
    if repeated:
        a += " FY 2025 gross 1,325,000, age 35, old/new pairs " + str(repeated) + "."
    return MODEL, a, b, {"cases": len(results), "repeats": len(repeated)}


def read_pair(answer):
    if not isinstance(answer, dict):
        return None
    pair = [answer.get(k) for k in ("old", "new")]
    return pair if all(type(v) == int and v >= 0 for v in pair) else None
