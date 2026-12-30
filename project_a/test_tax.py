import unittest
from decimal import Decimal

from check import cases, official
from project_a.parser import parse
from project_a.tax import COMPILED, HAND, calculate, totals


class SalaryTests(unittest.TestCase):
    def test_both_years_and_official(self):
        self.assertEqual(len(official), 60)
        for row in cases + official:
            for policy in [HAND, COMPILED]:
                result = calculate(row["input"], row["year"], policy)
                self.assertEqual(totals(result), row["expected"])
                for name in ["old", "new"]:
                    trace = result[name]
                    tax = sum(
                        trace.get("115BAC", trace.get("First Schedule")).values(),
                        Decimal(0),
                    )
                    self.assertEqual(
                        tax
                        - trace["87A"]
                        - trace["87A relief"]
                        + trace["Finance Act surcharge"]
                        - trace["surcharge relief"]
                        + trace["Finance Act cess"]
                        + trace["288B adjustment"],
                        trace["payable"],
                    )

    def test_questions(self):
        for s in [
            "Age 35 salary 10 LPA rent 2L nothing else",
            "age 34 salary 8 LPA salary 9 LPA no claims",
            "age 30 salary 12 lakh no claims",
        ]:
            self.assertIn("question", parse(s))

    def test_hinglish(self):
        self.assertEqual(
            parse(
                "Saalana salary 11 lakh umar 38 basic 6L HRA 2L kiraya 1L non-metro bas itna"
            )["input"],
            dict(
                salary=1100000,
                age=38,
                basic=600000,
                hra=200000,
                rent=100000,
                metro=False,
            ),
        )

    def test_invalid(self):
        for p in [
            dict(age=20, salary=-1),
            dict(age=20, salary=1, parents=1),
            dict(age=20, salary=1, unknown=0),
        ]:
            with self.assertRaises(ValueError):
                calculate(p, 2024)

    def test_rebate(self):
        self.assertEqual(
            calculate(dict(age=35, salary=1275000), 2025)["new"]["payable"], 0
        )
        self.assertEqual(
            calculate(dict(age=35, salary=1285000), 2025)["new"]["payable"], 10400
        )

    def test_senior(self):
        self.assertEqual(
            calculate(
                dict(age=60, salary=2100000, health=60000, parents=60000, senior=True),
                2025,
            )["old"]["288A"],
            1950000,
        )
