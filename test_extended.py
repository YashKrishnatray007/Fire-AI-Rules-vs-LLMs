import io
import json
import random
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gemini
from demo import batches, model, process
from project_a.fixtures import expected
from project_a.parser import parse
from project_a.service import answer
from project_a.tax import COMPILED, HAND, calculate, totals
from project_b.audit import audit, sample
from project_b.quality import detect, inject


class TaxRegression(unittest.TestCase):
    def test_generated_inputs(self):
        rng = random.Random(456)
        for _ in range(5000):
            y = rng.choice([2024, 2025])
            salary = rng.randint(100000, rng.choice([1800000, 5200000, 100000000]))
            p = dict(
                age=rng.randrange(20, 90),
                salary=salary,
                basic=salary // 2,
                hra=salary // 4,
                metro=bool(rng.getrandbits(1)),
                rent=rng.randint(0, salary),
                health=rng.randint(0, 70000),
                c=rng.randint(0, 200000),
                parents=rng.randint(0, 65000),
                senior=bool(rng.getrandbits(1)),
                interest=rng.randint(0, 250000),
                nps=rng.randint(0, 80000),
            )
            values = [expected(p, y, n) for n in [False, True]]
            for policy in [HAND, COMPILED]:
                self.assertEqual(totals(calculate(p, y, policy)), values, (p, y))

    def test_free_text(self):
        self.assertEqual(
            parse(
                "I'm 31 years old and I earn 18 LPA, I invested 1.5 lakh in 80C, no other deductions"
            )["input"],
            dict(age=31, salary=1800000, c=150000),
        )

    def test_bad_amounts(self):
        for s in [
            "Annual salary 12,34 age 31 no claims",
            "salary 8 LPA age 21 rent 20k monthly nothing else",
            "salary 8 LPA age 21 health 2 LPA nothing else",
        ]:
            self.assertIn("question", parse(s))

    def test_year_difference(self):
        r = answer("salary 12.75LPA age 30 no claims", 2025, "compiled")
        self.assertGreater(r["comparison"]["new"], r["new"]["payable"])

    def test_old_wins(self):
        r = answer(
            "Salary 10 LPA age 35 basic 5L hra 2L rent 3L metro interest 2L 80C 1L nothing else",
            2024,
            "hand",
        )
        self.assertEqual(r["choose"], "old")

    def test_unknown_year(self):
        with self.assertRaises(ValueError):
            calculate(dict(age=35, salary=999999), 2026)


class QualityRegression(unittest.TestCase):
    def test_csv_roundtrip(self):
        rows, _ = inject(batches[0], "chronology", 0.05)
        result = process({"csv": sample(rows)})
        self.assertEqual(result["counts"]["chronology"], 5)
        self.assertEqual(result["rows"], 100)

    def test_csv_rejects_bad_headers(self):
        for text in ["", "x,x\n1,2", "agency,created_date\nNYPD,2020"]:
            with self.assertRaises(ValueError):
                audit(text, model)

    def test_private_text(self):
        row = dict(
            batches[0][0], resolution_description="Contact: Avery Smith (212) 555-0109"
        )
        result = audit(sample([row]), model)
        self.assertEqual(result["counts"]["pii"], 1)
        self.assertNotIn("Avery", str(result))
        self.assertNotIn("555", str(result))

    def test_open_without_close_time(self):
        row = dict(
            batches[0][0],
            status="Open",
            closed_date="",
            resolution_description="Issue not yet resolved",
        )
        a = detect([row], model, "hybrid")
        self.assertFalse(a["date"] or a["resolution"])

    def test_bad_coordinates(self):
        result = audit(sample([dict(batches[0][0], latitude="NaN")]), model)
        self.assertEqual(result["counts"]["type"], 1)

    def test_demo_all_checks(self):
        for kind in "schema type date swap exact near nulls chronology zip category resolution pii".split():
            for rate in [1, 50]:
                result = process(dict(kind=kind, batch=25, rate=rate))
                for m in result:
                    self.assertEqual(m["total"] + m["extra"], len(m["details"]))
                    self.assertLessEqual(m["hits"], m["total"])


class GeminiContract(unittest.TestCase):
    def test_offline_miss(self):
        with patch("gemini.urlopen") as mock:
            self.assertIsNone(gemini.ask("test cache miss", "test", False))
            mock.assert_not_called()

    def test_replay_without_network(self):
        payload = {
            "candidates": [{"content": {"parts": [{"text": '{"old": 0,"new": 0}'}]}}]
        }
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(gemini, "CACHE", Path(tmp)),
            patch.dict("os.environ", GEMINI_API_KEY="test-only", GEMINI_INTERVAL="0"),
            patch(
                "gemini.urlopen", return_value=io.BytesIO(json.dumps(payload).encode())
            ) as mock,
        ):
            fresh = gemini.ask("synthetic", "mock", True)
            self.assertEqual(fresh["answer"], dict(old=0, new=0))
            self.assertEqual(fresh, gemini.ask("synthetic", "mock", False))
            mock.assert_called_once()
            self.assertNotIn("test-only", next(Path(tmp).glob("*.json")).read_text())
