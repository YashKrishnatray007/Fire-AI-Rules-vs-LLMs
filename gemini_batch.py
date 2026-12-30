"""Secondary tax experiment. Keep grouped prompts separate from individual trials."""

import argparse
import json
from pathlib import Path

from check import cases
from gemini import MODEL, ask
from live import read_pair
from project_a.llm import annual_brief


def batches():
    for year in (2024, 2025):
        rows = [(i, r) for i, r in enumerate(cases) if r["year"] == year]
        for start in range(0, len(rows), 20):
            block = rows[start : start + 20]
            inputs = {str(i): r["input"] for i, r in block}
            prompt = (
                annual_brief(year)
                + f"""
FY starting {year}. Independently calculate final old and new regime taxes for each numbered salary record. Apply deductions, marginal rates, rebate, surcharge, relief, cess and rounding. Output only one JSON object keyed by the input IDs. Each ID maps to an object with exactly two integer INR values named old and new. Do not include explanations. Records:
"""
                + json.dumps(inputs, sort_keys=True)
            )
            yield f"tax-{year}-{start}", prompt, block


def measure(live):
    rows = []
    for tag, prompt, block in batches():
        reply = ask(prompt, tag, live)
        if not reply:
            continue
        answers = reply["answer"]
        for i, r in block:
            pair = read_pair(answers.get(str(i))) if isinstance(answers, dict) else None
            rows.append(
                [
                    i,
                    r["year"],
                    tag,
                    round(reply["seconds"] * 1000),
                    *r["expected"],
                    *(pair or ["", ""]),
                ]
            )
        if live:
            print(tag, len(rows), flush=True)
    return rows


def export(rows):
    import csv

    if len(rows) != len(cases):
        raise SystemExit(
            f"Only {len(rows)} of {len(cases)} inputs covered. Resume with --live."
        )
    with Path("GEMINI_BATCH.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "fixture_index",
                "fy",
                "request",
                "request_ms",
                "expected_old",
                "expected_new",
                "gemini_old",
                "gemini_new",
            ]
        )
        writer.writerows(rows)
    print(MODEL, len(rows), sum(r[4:6] == r[6:] for r in rows), "exact")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    if args.live:
        import os

        from local_key import load_key

        if not os.environ.get("GEMINI_API_KEY"):
            os.environ["GEMINI_API_KEY"] = load_key()
    export(measure(args.live))
