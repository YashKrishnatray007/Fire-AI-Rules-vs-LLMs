import json
from pathlib import Path

from gemini import ask

from .tax import COMPILED, ROOT, validate

BRIEF = (ROOT / "brief.txt").read_text()


def annual_brief(year):
    """Only the applicable new-regime schedule should reach the query model."""
    start = BRIEF.index("2024 Finance")
    change = BRIEF.index("2025 Finance")
    end = BRIEF.index("In new regime")
    if year not in (2024, 2025):
        raise ValueError("Unknown FY")
    schedule = BRIEF[start:change] if year == 2024 else BRIEF[change:end]
    return BRIEF[:start] + schedule + BRIEF[end:]


def query(p, year, tag, live):
    validate(p, year)
    return ask(
        annual_brief(year)
        + "\nCompute both final taxes. Return JSON object with integer old, integer new, choose, savings and a breakdown object mapping each regime to clause amounts. "
        + json.dumps(dict(year=year, input=p)),
        tag,
        live,
    )


def compile_policy():
    def shape(obj):
        if isinstance(obj, dict):
            return {k: shape(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [shape(i) for i in obj]
        return "integer"

    result = ask(
        BRIEF
        + "\nCompile these rules as JSON using this exact structure. Bands use lower bounds. health and parents use non-senior caps. max_rate is surcharge. "
        + json.dumps(shape(COMPILED)),
        "compile",
        True,
    )
    Path("candidate.json").write_text(json.dumps(result["answer"], indent=2))
    print("Exact match to reviewed policy:", result["answer"] == COMPILED)
