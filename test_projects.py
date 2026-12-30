"""Cross-project release checks, including real requests to a temporary loopback server."""

import csv
import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from check import cases
from demo import Handler, batches
from live import read_pair, score_groups
from project_a.llm import annual_brief
from project_a.tax import COMPILED, HAND, ROOT, calculate
from project_b.quality import KINDS
from project_b.snapshot import load


class ContractTests(unittest.TestCase):
    def test_unique_profiles(self):
        self.assertEqual(
            len(cases), len({json.dumps(r, sort_keys=True) for r in cases})
        )
        for y in (2024, 2025):
            self.assertGreaterEqual(sum(r["year"] == y for r in cases), 200)

    def test_policy_diff(self):
        self.assertEqual(COMPILED, HAND)
        self.assertNotIn("2024 Finance", annual_brief(2025))
        self.assertNotIn("2025 Finance", annual_brief(2024))

    def test_official_inputs(self):
        for year, file in [(2024, "official.csv"), (2025, "official_2025.csv")]:
            with (ROOT / file).open() as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(set(r["gross"] for r in rows)), 30)
            for row in rows:
                answer = calculate(dict(age=35, salary=int(row["gross"])), year)
                for key in ("old", "new"):
                    self.assertEqual(answer[key]["288A"], int(row[key + "_net"]))
                    self.assertEqual(answer[key]["payable"], int(row[key]))

    def test_holdout_is_separate(self):
        _, rows = load()
        self.assertEqual(len({r["unique_key"] for r in rows}), 9000)
        self.assertTrue(all(r["created_date"].startswith("2023-") for r in rows))
        test = {r["unique_key"] for b in batches for r in b}
        self.assertEqual(len(test), 2500)
        self.assertTrue(test.isdisjoint(r["unique_key"] for r in rows[:6000]))

    def test_malformed_model_output(self):
        for value in (None, {}, {"old": True, "new": 0}, {"old": 1, "new": -1}):
            self.assertIsNone(read_pair(value))
        baseline = dict(answer={"0": {"pii": []}}, seconds=1)
        invalid = dict(answer={"0": {"pii": [100]}}, seconds=1)
        self.assertEqual(score_groups([(invalid, [("pii", {0})])], baseline), {})

    def test_review_scoring(self):
        control = dict(answer={"0": {"date": [2]}}, seconds=0.4)
        dirty = dict(answer={"0": {"date": [0, 1]}}, seconds=0.6)
        hit, fp, speed, _ = score_groups([(dirty, [("date", {1, 2})])], control)["date"]
        self.assertEqual((hit, fp, speed), (0.5, 0.05, 40))


class Quiet(Handler):
    def log_message(self, *args):
        pass


class WebTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.http = ThreadingHTTPServer(("127.0.0.1", 0), Quiet)
        cls.url = f"http://127.0.0.1:{cls.http.server_port}"
        cls.thread = threading.Thread(target=cls.http.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.http.shutdown()
        cls.thread.join()
        cls.http.server_close()

    def post(self, **p):
        req = Request(
            self.url + "/run",
            json.dumps(p).encode(),
            {"Content-Type": "application/json"},
        )
        with urlopen(req, timeout=5) as stream:
            return json.load(stream)

    def test_both_tax_paths(self):
        for k in ("compiled", "hand"):
            for y, value in [(2024, 85280), (2025, 10400)]:
                r = self.post(
                    engine=k, year=y, text="Salary 12.85 LPA age 35 no claims"
                )
                self.assertEqual(r["new"]["payable"], value)
            self.assertIn(
                "question", self.post(engine=k, year=2025, text="salary 10 LPA")
            )

    def test_quality_api(self):
        for kind in KINDS:
            result = self.post(kind=kind, rate=10, batch=2)
            self.assertEqual([r["method"] for r in result], ["rule", "stat", "hybrid"])

    def test_csv_api(self):
        with urlopen(self.url + "/sample.csv", timeout=5) as stream:
            csv_text = stream.read().decode()
        self.assertEqual(self.post(csv=csv_text)["counts"]["chronology"], 5)

    def test_invalid_batch(self):
        with self.assertRaises(HTTPError) as exc:
            self.post(kind="date", rate=100, batch=26)
        self.assertEqual(exc.exception.code, 400)

    def test_rejects_fractional_year(self):
        with self.assertRaises(HTTPError):
            self.post(engine="hand", year=2024.9, text="Salary 10 LPA age 30 no claims")

    def test_conflicting_structured_data(self):
        with self.assertRaises(HTTPError):
            self.post(
                engine="hand",
                year=2024,
                text='{"salary":900000,"salary":1200000,"age":31}',
            )


class LivePathTests(unittest.TestCase):
    def test_sample_request_plan(self):
        from unittest.mock import patch

        from live import evaluate

        calls = []

        def mock_ask(prompt, tag, enabled):
            if not enabled:
                return None
            calls.append(tag)
            if tag == "clean" or tag.startswith("group"):
                answer = {str(i): {k: [] for k in KINDS} for i in range(3)}
            else:
                answer = {"old": 0, "new": 0}
            return {"answer": answer, "seconds": 1.0}

        with patch("project_a.llm.ask", mock_ask), patch("project_b.llm.ask", mock_ask):
            _, _, quality, coverage = evaluate(cases, batches, "sample")
        self.assertEqual(coverage, {"cases": 2, "repeats": 10})
        self.assertEqual(set(quality), set(KINDS))
        self.assertEqual(len(set(calls)), 17)
        self.assertEqual(len(calls), 17)

    def test_empty_and_invalid_csv(self):
        from demo import process

        for text in ("", "\n", "x,y\na,b", "x,x\n1,1"):
            with self.assertRaises(ValueError):
                process({"csv": text})
