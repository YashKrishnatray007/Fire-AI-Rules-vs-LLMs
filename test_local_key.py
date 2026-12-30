import os
import tempfile
import unittest
from unittest.mock import patch

from local_key import credential_path, load_key, save_key


@unittest.skipUnless(os.name == "nt", "Windows DPAPI only")
class KeyStorageTests(unittest.TestCase):
    def test_private_round_trip(self):
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.dict(os.environ, {"LOCALAPPDATA": folder}),
        ):
            self.assertEqual(load_key(), "")
            value = "fixture-only-fake-key"
            save_key(value)
            self.assertNotIn(value, credential_path().read_text())
            self.assertEqual(load_key(), value)

    def test_invalid_key(self):
        for value in ("", "two words", "a\nb"):
            with self.assertRaises(ValueError):
                save_key(value)
