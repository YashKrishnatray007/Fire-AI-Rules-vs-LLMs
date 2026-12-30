import unittest

from demo import process
from project_b.bench import KINDS, data, detect, inject


class QualityTests(unittest.TestCase):
    def test_faults(self):
        _, _, m, b = data()
        sample = b[0]
        before = [r.copy() for r in sample]
        for k in KINDS:
            dirty, labels = inject(sample, k)
            self.assertEqual((dirty, labels), inject(sample, k))
            self.assertEqual(labels, {i for i, r in enumerate(dirty) if r != sample[i]})
            self.assertEqual(sample, before)
            for family in ["rule", "stat", "hybrid"]:
                flags = detect(dirty, m, family)
                self.assertEqual(set(flags), set(KINDS))
            self.assertEqual(len(process(dict(kind=k, rate=10))), 3)

    def test_invalid_rate(self):
        with self.assertRaises(ValueError):
            inject([], "exact", 0)

    def test_no_leaks(self):
        _, _, m, b = data()
        dirty, _ = inject(b[0], "pii")
        alerts = detect(dirty, m, "hybrid")["pii"]
        self.assertTrue(alerts)
        self.assertNotIn("example.org", str(alerts))
        self.assertNotIn("Patel", str(alerts))
