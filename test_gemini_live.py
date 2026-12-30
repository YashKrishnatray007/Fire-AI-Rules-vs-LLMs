"""No external calls. Validate the scoring boundary and transient failure handling."""

import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

import gemini
from check import cases
from gemini_batch import batches, measure


class EvaluationTests(unittest.TestCase):
    def test_no_answers_in_prompts(self):
        indices = []
        for tag, prompt, block in batches():
            sent = json.loads(prompt.split("Records:\n")[-1])
            self.assertEqual(sent, {str(i): r["input"] for i, r in block})
            self.assertEqual(len({r["year"] for i, r in block}), 1)
            self.assertLessEqual(len(block), 20)
            indices.extend(i for i, r in block)
        self.assertEqual(sorted(indices), list(range(len(cases))))

    def test_no_reordering_or_guessing_missing_values(self):
        block = [(0, cases[0]), (1, cases[1]), (2, cases[2])]
        fake = {
            "seconds": 1,
            "answer": {"2": {"old": 1, "new": 2}, "0": {"old": False, "new": 2}},
        }
        with (
            patch("gemini_batch.batches", return_value=[("test", "text", block)]),
            patch("gemini_batch.ask", return_value=fake),
        ):
            rows = measure(False)
        self.assertEqual([r[-2:] for r in rows], [["", ""], ["", ""], [1, 2]])

    def test_temporary_failure_retries_but_quota_stops(self):
        def error(code):
            return HTTPError("https://example.invalid", code, "Test", {}, None)

        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(gemini, "CACHE", Path(tmp)),
            patch.dict(os.environ, GEMINI_API_KEY="test"),
            patch("gemini.time.sleep"),
            patch(
                "gemini.urlopen",
                side_effect=[error(503), io.BytesIO(b"{}"), error(429)],
            ) as mock,
        ):
            self.assertEqual(gemini.ask("fixture", "temp", True)["retries"], 1)
            with self.assertRaises(HTTPError):
                gemini.ask("fixture", "quota", True)
            self.assertEqual(mock.call_count, 3)
