"""A deliberately narrow grammar. Never compute from an unconsumed claim."""

import re
from decimal import Decimal

from .tax import validate

LABELS = {
    "salary": "salary",
    "gross": "salary",
    "vetan": "salary",
    "pay": "salary",
    "age": "age",
    "umar": "age",
    "80c": "c",
    "nps": "nps",
    "80ccd(1b)": "nps",
    "health": "health",
    "parents": "parents",
    "interest": "interest",
    "basic": "basic",
    "hra": "hra",
    "rent": "rent",
    "kiraya": "rent",
}
NUMBER = re.compile(
    r"\b("
    + "|".join(map(re.escape, LABELS))
    + r")\s*(?:is |hai |of )?[=: ]*\s*(?:rs\.?|inr|₹)?\s*(\d+(?:\.\d+)?)\s*(lakhs?|lpa|lac|l|k|crore)?\b"
)


def parse(text):
    if not isinstance(text, str) or len(text) > 2000:
        return {"question": "Can you give a short salary description?"}
    s = text.lower().strip()
    if re.search(r"\b(?:approx|roughly|maybe|either|around|about)\b", s) or re.search(
        r"\bor\b", s.replace("no investments or deductions", "")
    ):
        return {"question": "Which exact annual amounts should I use?"}
    # Group separators are allowed only for valid Indian or international amounts.
    for token in re.findall(r"\d+(?:,\d+)+", s):
        if not re.fullmatch(r"(?:\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d{2})+,\d{3})", token):
            return {"question": "Can you rewrite the amount without commas?"}
    s = re.sub(r"(?<=\d),(?=\d)", "", s)
    s = re.sub(
        r"\b(?:i am|i'm|main|meri umar hai)\s+(\d{1,3})\s*(?:years? old|saal ka|saal ki)?\b",
        r"age \1 ",
        s,
    )
    s = re.sub(
        r"\b(?:i earn|i make|kamata hoon|kamati hoon|gross salary)\b", "salary", s
    )
    s = re.sub(r"\b(?:home loan interest|housing loan interest)\b", "interest", s)
    s = re.sub(r"\b(?:health insurance|medical premium)\b", "health", s)
    s = re.sub(
        r"\b(?:no other deductions|no investments or deductions|aur kuch nahi|koi deduction nahi)\b",
        "nothing else",
        s,
    )
    s = re.sub(
        r"\b(?:invested|invest|put)\s+(\d+(?:\.\d+)?\s*(?:lakh|k|l)?)\s+(?:in|under)\s+(80c|nps)\b",
        r"\2 \1",
        s,
    )
    s = re.sub(r"\b(?:per annum|a year)\b", "annual", s)
    annual = bool(re.search(r"\b(?:annual|yearly|saalana|per year)\b|\d\s*lpa\b", s))
    if re.search(r"\b(?:monthly|per month|mahina|mahine)\b", s):
        return {
            "question": "What are the annual gross salary and annual claims? Please convert any monthly figures."
        }
    p = {}

    def extract(m):
        k = LABELS[m[1]]
        if k in p:
            raise ValueError(f"You mentioned {k} twice. Which amount is correct?")
        amount = Decimal(m[2]) * (
            {"k": 1000, "crore": 10000000}.get(m[3], 100000) if m[3] else 1
        )
        if amount > 10**12 or (m[3] == "lpa" and k != "salary"):
            raise ValueError("Can you confirm annual rupee amounts for each field?")
        if amount != int(amount) or (k == "age" and m[3]):
            raise ValueError("Can you supply whole rupees and age in years?")
        p[k] = int(amount)
        return " "

    try:
        s = NUMBER.sub(extract, s)
        for flag, yes, no in [
            ("senior", "senior parents", "younger parents"),
            ("metro", "metro", "non-metro"),
        ]:
            found = re.findall(r"\b(" + no + "|" + yes + r")\b", s)
            if len(found) > 1:
                raise ValueError("Please confirm " + flag + " status?")
            if found:
                p[flag] = found[0] == yes
                s = s.replace(found[0], " ")
        if "salary" not in p:
            raise ValueError("What is your annual gross salary including HRA?")
        if "age" not in p:
            raise ValueError("How old were you at the end of the financial year?")
        if not annual:
            raise ValueError("Are these annual figures?")
        if not re.search(
            r"\b(no deductions|nothing else|no other claims|bas itna|no claims)\b", s
        ):
            raise ValueError(
                "Any HRA, 80C, extra NPS, medical premiums or home interest? List them or say nothing else."
            )
        if re.search("no deductions|no claims", s) and any(
            k not in ("age", "salary") for k in p
        ):
            raise ValueError("You listed claims and denied them. Which apply?")
        s = re.sub(
            r"\b(no deductions|nothing else|no other claims|bas itna|no claims|my|i|am|mera|meri|hai|annual|yearly|saalana|per year|gross|and|years|old|please|compare|tax)\b",
            " ",
            s,
        )
        if s.strip(" .,;!\n"):
            raise ValueError(
                "Can you clarify this part using annual amounts? " + s.strip()
            )
        if ("rent" in p or "metro" in p) and "hra" not in p:
            raise ValueError("How much HRA did you receive, including zero?")
        if "senior" in p and "parents" not in p:
            raise ValueError("How much eligible parental premium did you pay?")
        if "hra" in p and p["hra"] == 0 and p.get("rent", 0):
            raise ValueError(
                "You reported rent without HRA. Can you confirm which claims apply?"
            )
        validate(p, 2024)
        return {"input": p}
    except ValueError as e:
        return {"question": str(e)}
