import json
from decimal import ROUND_HALF_UP
from decimal import Decimal as D
from pathlib import Path

ROOT = Path(__file__).parent
COMPILED = json.loads((ROOT / "compiled.json").read_text())
CAPS = dict(c=150000, nps=50000, health=25000, parents=25000, interest=200000)
CLAUSES = dict(
    c="80C", nps="80CCD(1B)", health="80D self", parents="80D parents", interest="24(b)"
)
HAND = {
    "old": dict(
        standard=50000,
        bands=[[0, 0], [250000, 5], [500000, 20], [1000000, 30]],
        rebate=[500000, 12500],
        max_rate=37,
    ),
    "2024": dict(
        standard=75000,
        bands=[
            [0, 0],
            [300000, 5],
            [700000, 10],
            [1000000, 15],
            [1200000, 20],
            [1500000, 30],
        ],
        rebate=[700000, 25000],
        max_rate=25,
    ),
    "2025": dict(
        standard=75000,
        bands=[[400000 * i, i * 5] for i in range(7)],
        rebate=[1200000, 60000],
        max_rate=25,
    ),
    "caps": CAPS,
    "cess": 4,
    "surcharge": [[5000000, 10], [10000000, 15], [20000000, 25], [50000000, 37]],
}


def validate(p, year):
    if (
        not isinstance(p, dict)
        or type(year) != int
        or year not in (2024, 2025)
        or not {"age", "salary"} <= p.keys()
    ):
        raise ValueError("Provide FY start (2024 or 2025), age and annual salary.")
    for k, v in p.items():
        if k in ("metro", "senior"):
            if type(v) != bool:
                raise ValueError(k + " must be boolean")
        elif (
            k not in {*CAPS, "salary", "age", "hra", "rent", "basic"}
            or type(v) != int
            or not 0 <= v <= 10**12
        ):
            raise ValueError("Invalid field or amount: " + k)
    if not 1 <= p["age"] <= 120 or p.get("basic", 0) + p.get("hra", 0) > p["salary"]:
        raise ValueError("Check age and salary components.")
    if p.get("parents") and "senior" not in p:
        raise ValueError("Is either covered parent a senior citizen?")
    if p.get("hra") and (not {"basic", "rent", "metro"} <= p.keys() or not p["basic"]):
        raise ValueError("Supply qualifying basic, rent and metro status.")


def ten(x):
    return int(D(x).quantize(D("1E1"), rounding=ROUND_HALF_UP))


def regime(p, config, key):
    rule = config[key]
    old = key == "old"
    bands = list(rule["bands"])
    deductions = {"16(ia)": min(p["salary"], rule["standard"])}
    if old:
        basic = D(p.get("basic", 0))
        deductions["10(13A) Rule 2A"] = min(
            p.get("hra", 0),
            max(0, p.get("rent", 0) - basic / 10),
            basic * (5 if p.get("metro") else 4) / 10,
        )
        if p["age"] >= 60:
            bands[1] = [500000 if p["age"] >= 80 else 300000, 5]
        for k, cap in config["caps"].items():
            if (k == "health" and p["age"] >= 60) or (
                k == "parents" and p.get("senior")
            ):
                cap *= 2
            deductions[CLAUSES[k]] = min(cap, p.get(k, 0))
    net = max(0, p["salary"] - sum(deductions.values()))
    income = ten(net)

    def slices(x):
        return {
            f"{lo} at {r}%": D(min(x, hi) - lo) * r / 100
            for (lo, r), (hi, _) in zip(bands, bands[1:] + [[x, 0]])
            if x > lo
        }

    detail = slices(income)
    base = sum(detail.values(), D(0))
    limit, cap = rule["rebate"]
    rebate = min(base, cap) if income <= limit else 0
    relief = max(0, base - (income - limit)) if not old and income > limit else 0
    tax = base - rebate - relief
    previous = surcharge = marginal = 0
    for threshold, rate in config["surcharge"]:
        if income <= threshold:
            break
        rate = min(rate, rule["max_rate"])
        surcharge = tax * rate / 100
        ceiling = (
            sum(slices(threshold).values()) * (100 + previous) / 100
            + income
            - threshold
        )
        marginal = max(0, tax + surcharge - ceiling)
        previous = rate
    subtotal = tax + surcharge - marginal
    cess = subtotal * config["cess"] / 100
    return {
        "gross": p["salary"],
        "deductions": deductions,
        "288A": income,
        "First Schedule" if old else "115BAC": detail,
        "87A": rebate,
        "87A relief": relief,
        "Finance Act surcharge": surcharge,
        "surcharge relief": marginal,
        "Finance Act cess": cess,
        "288B adjustment": ten(subtotal + cess) - subtotal - cess,
        "payable": ten(subtotal + cess),
    }


def calculate(p, year, config=HAND):
    validate(p, year)
    old, new = [regime(p, config, k) for k in ("old", str(year))]
    delta = old["payable"] - new["payable"]
    return dict(
        fy=year,
        old=old,
        new=new,
        choose="new" if delta > 0 else "old" if delta < 0 else "tie",
        savings=abs(delta),
    )


def totals(result):
    return [result[k]["payable"] for k in ("old", "new")]
