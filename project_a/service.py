"""Run python -m project_a.service 2025 "Salary 15 LPA age 32 no claims"."""

import argparse
import json

from .parser import parse
from .tax import COMPILED, HAND, calculate


def unique_values(pairs):
    item = {}
    for key, value in pairs:
        if key in item:
            raise ValueError(f"Duplicate field {key}. Which value applies?")
        item[key] = value
    return item


def answer(text, year, engine):
    if engine not in ("hand", "compiled", "gemini"):
        raise ValueError("Unsupported engine")
    result = (
        {"input": json.loads(text, object_pairs_hook=unique_values)}
        if text.lstrip().startswith("{")
        else parse(text)
    )
    if "question" in result:
        return result
    p = result["input"]
    if engine == "gemini":
        from .llm import query

        return query(p, year, "cli", True)
    policy = COMPILED if engine == "compiled" else HAND
    current = calculate(p, year, policy)
    other = calculate(p, 2025 if year == 2024 else 2024, policy)
    return {
        **current,
        "inputs": p,
        "comparison": {
            "fy": other["fy"],
            "old": other["old"]["payable"],
            "new": other["new"]["payable"],
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("year", type=int, choices=[2024, 2025])
    parser.add_argument("text")
    parser.add_argument(
        "--engine", choices=["hand", "compiled", "gemini"], default="hand"
    )
    args = parser.parse_args()
    try:
        print(
            json.dumps(answer(args.text, args.year, args.engine), indent=2, default=str)
        )
    except ValueError as e:
        parser.error(str(e))
