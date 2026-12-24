import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import chdir, redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from chainpulse.__main__ import clean, main
from chainpulse.sample import IDS, load_demo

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
            capture_output=True, encoding="utf-8", timeout=20, check=False,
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

    def test_broken_bundle_is_a_visible_attempt(self):
        self.invoke()
        with patch("chainpulse.store.load_demo", side_effect=ValueError("missing sample ID")):
            self.assertIn("checked=0", self.invoke("refresh", code=1))
        status = self.invoke("status")
        self.assertIn("missing sample ID", status)
        self.assertIn("Last success: #1", status)
        self.assertIn("unchanged=5", self.invoke())

    def invoke(self, *args, code=0):
        output = StringIO()
        with chdir(self.cwd), redirect_stdout(output), redirect_stderr(output):
            result = main(list(args))
        self.assertEqual(result, code, output.getvalue())
        return output.getvalue()

    def test_live_failure_and_offline_inspection(self):
        data = load_demo()
        with patch("chainpulse.live.fetch", side_effect=lambda client, key: data[key]):
            self.assertIn("inserted=5", self.invoke("refresh", "--live"))
        with patch("chainpulse.live.fetch", side_effect=[
            data[IDS[0]], ValueError("simulated\x1b[0m\nerror")
        ]):
            output = self.invoke("refresh", "--live", code=1)
            for item in ("checked=2", "failed=1", "unfinished=3", "updated=0", IDS[1]):
                self.assertIn(item, output)
            self.assertNotIn("\x1b", output)
        with patch("httpx.Client.send", side_effect=AssertionError("unexpected network")) as send:
            status = self.invoke("status", "--live")
            self.assertIn("Attempt #2 failed", status)
            self.assertIn("Last success: #1", status)
            self.assertIn("Published:", self.invoke("show", IDS[0], "--live"))
            self.assertIn("No complete import", self.invoke("status"))
            self.assertIn("inserted=5", self.invoke())
            send.assert_not_called()
        with patch("chainpulse.live.fetch", side_effect=lambda client, key: data[key]):
            self.assertIn("unchanged=5", self.invoke("refresh", "--live"))
        status = self.invoke("status", "--live")
        self.assertIn("Last success: #3", status)
        self.assertIn("Attempt #2 failed", status)
