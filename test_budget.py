import unittest
from copy import deepcopy
from unittest.mock import patch

from budget_drill import install, paired_model, replay
from check import cases
from project_a.tax import COMPILED, HAND, calculate, totals


class BudgetTests(unittest.TestCase):
    def test_missing_policy_stops_requests(self):
        old = deepcopy(HAND)
        del old["2025"]
        rows = [r for r in cases if r["year"] == 2025]
        self.assertEqual(replay(old, rows), (0, len(rows)))

    def test_wrong_version_cannot_replace_approved_schedule(self):
        old = deepcopy(HAND)
        del old["2025"]
        with self.assertRaises(ValueError):
            install(old, old["2024"])
        self.assertNotIn("2025", old)

    def test_two_years_and_rollback(self):
        for policy in (HAND, COMPILED):
            before = deepcopy(policy)
            schedule = before.pop("2025")
            after = install(before, schedule)
            schedule["bands"].clear()
            self.assertEqual(replay(after, cases), (0, 0))
            self.assertNotIn("2025", before)
            self.assertEqual(
                replay(before, [r for r in cases if r["year"] == 2024]), (0, 0)
            )

    def test_real_law_delta(self):
        profile = {"age": 35, "salary": 1285000}
        a, b = [totals(calculate(profile, y)) for y in (2024, 2025)]
        self.assertEqual(a[0], b[0])
        self.assertEqual((a[1], b[1]), (85280, 10400))

    def test_paired_model_ignores_unmatched_answers(self):
        with patch("budget_drill.query", return_value=None):
            self.assertIn("unmeasured", paired_model(cases))

    def test_model_pair_scoring(self):
        rows = [r for r in cases if r["input"]["salary"] == 1275000][:2]
        self.assertEqual({r["year"] for r in rows}, {2024, 2025})

        def fake(profile, year, tag, live):
            self.assertFalse(live)
            old, new = totals(calculate(profile, year))
            return {"answer": {"old": old, "new": new}, "seconds": 1}

        with patch("budget_drill.query", side_effect=fake):
            report = paired_model(rows)
        self.assertIn("produced 1 silent", report)
        self.assertIn("0 silent errors remained", report)
