"""Independent reference: integrate through tax hinge functions, in integer paise."""

import json
from pathlib import Path


def expected(p, year, new):
    g = p["salary"]
    age = p.get("age", 35)
    if new:
        net = g - 75000
        steps = (
            [(300000, 5), (700000, 5), (1000000, 5), (1200000, 5), (1500000, 10)]
            if year == 2024
            else [(i * 400000, 5) for i in range(1, 7)]
        )
        limit = 700000 if year == 2024 else 1200000
    else:
        allowance = min(
            p.get("hra", 0),
            max(0, p.get("rent", 0) - p.get("basic", 0) / 10),
            p.get("basic", 0) * (0.5 if p.get("metro") else 0.4),
        )
        net = g - 50000 - allowance
        for k, c in [
            ("c", 150000),
            ("nps", 50000),
            ("health", 50000 if age >= 60 else 25000),
            ("parents", 50000 if p.get("senior") else 25000),
            ("interest", 200000),
        ]:
            net -= min(p.get(k, 0), c)
        steps = [
            (250000 if age < 60 else 300000 if age < 80 else 500000, 5),
            (500000, 15),
            (1000000, 10),
        ]
        limit = 500000
    x = max(0, int(net + 5) // 10 * 10)
    if x <= limit:
        return 0

    def base(t):
        return sum(max(0, t - b) * r for b, r in steps)

    tax = min(base(x), 100 * (x - limit)) if new else base(x)
    prev = 0
    for threshold, rate in [
        (5000000, 10),
        (10000000, 15),
        (20000000, 25),
        (50000000, 25 if new else 37),
    ]:
        if x > threshold:
            tax = min(
                base(x) * (100 + rate) // 100,
                base(threshold) * (100 + prev) // 100 + 100 * (x - threshold),
            )
            prev = rate
    return ((tax * 104 + 50000) // 100000) * 10


def candidates():
    for year in (2024, 2025):
        for offset, limits in [
            (50000, [0, 250000, 300000, 500000, 1000000]),
            (
                75000,
                [
                    0,
                    300000,
                    400000,
                    700000,
                    800000,
                    1000000,
                    1200000,
                    1500000,
                    1600000,
                    2000000,
                    2400000,
                    722220,
                    1270590,
                ],
            ),
        ]:
            for limit in limits + [5000000, 10000000, 20000000, 50000000]:
                for delta in (-10, -5, -1, 0, 4, 5, 10, 50000, 800000):
                    yield year, dict(salary=offset + limit + delta, age=35)
        for age in [59, 60, 79, 80]:
            for salary in [350000, 550010, 1050000, 3200000]:
                yield year, dict(age=age, salary=salary)
        for key, cap in [
            ("c", 150000),
            ("nps", 50000),
            ("health", 25000),
            ("parents", 25000),
            ("parents", 50000),
            ("interest", 200000),
        ]:
            for d in [-100, 0, 100]:
                yield (
                    year,
                    dict(age=35, salary=2300000, senior=cap == 50000, **{key: cap + d}),
                )
        for metro in [True, False]:
            for rent in [0, 60000, 60010, 200000, 400000]:
                yield (
                    year,
                    dict(
                        age=35,
                        salary=2000000,
                        basic=600000,
                        hra=350000,
                        rent=rent,
                        metro=metro,
                    ),
                )

        # Include both sides of senior thresholds, HRA caps and half-ten rounding.
        for age in (60, 80):
            for d in (-10, -5, 0, 4, 5, 10):
                yield year, dict(age=age, salary=550000 + d)
                yield year, dict(age=age, salary=1950000, health=50000 + d)
        for metro, cap in ((False, 240000), (True, 300000)):
            for d in (-100, 0, 100):
                yield (
                    year,
                    dict(
                        age=39,
                        salary=1850000,
                        basic=600000,
                        hra=cap + d,
                        rent=500000,
                        metro=metro,
                    ),
                )
                yield (
                    year,
                    dict(
                        age=39,
                        salary=1850000,
                        basic=600000,
                        hra=330000,
                        rent=60000 + cap + d,
                        metro=metro,
                    ),
                )
        for salary in (0, 1, 24999, 49999, 74999):
            yield year, dict(age=28, salary=salary)


def cases():
    seen = set()
    for year, p in candidates():
        key = (year, tuple(sorted(p.items())))
        if key not in seen:
            seen.add(key)
            yield year, p


if __name__ == "__main__":
    rows = [
        dict(year=y, input=p, expected=[expected(p, y, n) for n in [False, True]])
        for y, p in cases()
    ]
    Path(__file__).with_name("cases.json").write_text(json.dumps(rows, indent=1))
