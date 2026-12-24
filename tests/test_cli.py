import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from chainpulse.__main__ import clean
from chainpulse.sample import IDS

ROOT = Path(__file__).resolve().parents[1]


class CliTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.cwd = Path(temp.name)

    def cli(self, *args, code=0):
        result = subprocess.run(
            [sys.executable, "-m", "chainpulse", *args], cwd=self.cwd,
            env={**os.environ, "PYTHONPATH": str(ROOT), "PYTHONUTF8": "1"},
            capture_output=True, encoding="utf-8", timeout=20,
        )
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        return result.stdout + result.stderr

    def test_offline_session(self):
        self.assertIn("No complete import", self.cli("status"))
        self.assertFalse((self.cwd / ".chainpulse").exists())
        first = self.cli()
        self.assertIn("inserted=5", first)
        for key in IDS:
            self.assertIn(key, first)
        self.assertIn("Last success: #1", self.cli("status"))
        detail = self.cli("show", IDS[0])
        for label in ("https://api.osv.dev", "Summary:", "Modified:", "Published:", "Collected"):
            self.assertIn(label, detail)
        self.assertIn("unchanged=5", self.cli("refresh"))
        self.assertIn("No saved advisory", self.cli("show", "absent", code=1))

    def test_terminal_controls(self):
        self.assertEqual(clean("ab\x1b\n\u202e!"), "ab   !")
