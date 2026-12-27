import json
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

    def test_command_failures_are_sanitized_on_stderr(self):
        for command, target, prefix in [
            ("dashboard", "chainpulse.dashboard.serve", "Cannot start dashboard"),
            ("scan", "chainpulse.report.scan", "Scan failed"),
            ("npm-refresh", "chainpulse.catalog.refresh_catalog", "Catalog refresh failed"),
            ("kev-refresh", "chainpulse.feeds.refresh", "KEV refresh failed"),
        ]:
            out, err = StringIO(), StringIO()
            with (self.subTest(command=command), redirect_stdout(out), redirect_stderr(err),
                  patch(target, side_effect=ValueError("bad\ninput\x1b"))):
                self.assertEqual(main([command]), 1)
                self.assertEqual(out.getvalue(), "")
                self.assertEqual(err.getvalue(), f"{prefix}: bad input \n")

    def test_inventory_offline_session(self):
        with patch("httpx.Client", side_effect=AssertionError("network")):
            self.assertIn("No inventory", self.invoke("inventory-status", code=1))
            self.assertFalse((self.cwd / ".chainpulse").exists())
            first = self.invoke("inventory-refresh", "--offline")
            for part in ("projects=9", "listings=14", "remote-only=1", "repo-backed=4",
                         "npm=2", "pypi=1", "mcpb=1", "docker (archived)", "hosted_service=1"):
                self.assertIn(part, first)
            repeat = self.invoke("inventory-refresh", "--offline", "--source", "official", "npm")
            self.assertIn("unchanged=9", repeat)
            data = json.loads(self.invoke("inventory-status", "--demo", "--json"))
            self.assertEqual(data["coverage"], {"pending_manifest": 4, "unchecked": 5})
            self.assertEqual(data["by_source"]["official"]["listings"], 9)
            notes = self.invoke("inventory-show", "@example/notes", "--demo")
            for key in ("official", "awesome", "docker", "npm", "https://github.com/example/notes"):
                self.assertIn(key, notes)
            uuid = notes.splitlines()[0].split(" | ")[1]
            self.assertEqual(self.invoke("inventory-show", uuid, "--demo"), notes)
            self.assertIn("unchecked", self.invoke("inventory-show", "demo.example/hosted", "--demo"))
            self.assertIn("No matching", self.invoke("inventory-show", "absent", "--demo", code=1))
            self.assertIn("No inventory", self.invoke("inventory-status", code=1))
            self.assertEqual([p.name for p in (self.cwd / ".chainpulse").iterdir()],
                             ["inventory-demo.duckdb"])

    def test_inventory_capped_refresh_progress_and_warning(self):
        from chainpulse import inventory

        page = json.loads(inventory.SAMPLE.read_bytes())
        page["metadata"]["nextCursor"] = "another-page"
        with patch("chainpulse.inventory.download", return_value=json.dumps(page)) as download:
            output = self.invoke("inventory-refresh", "--source", "official", "--max-pages", "1")
            download.assert_called_once()
        self.assertIn("page 1 | 9 listings staged", output)
        self.assertIn("checkpoint unchanged", output)
        self.assertEqual(json.loads(self.invoke("inventory-status", "--json"))["checkpoints"], [])

    def test_inventory_source_selection_and_controls(self):
        from chainpulse import inventory

        self.assertIn("must be positive", self.cli("inventory-refresh", "--max-pages", "0", code=2))
        self.invoke("inventory-refresh", "--source", "reference", "--offline")
        self.assertEqual(json.loads(self.invoke("inventory-status", "--demo", "--json"))["sources"],
                         {"reference": 2})
        name = "unsafe\x1b[31m\n\u202ename"
        with chdir(self.cwd):
            row = inventory.listing("test", name, "url\x1b[31m")
            inventory.collect(inventory.store_path(), "test", lambda _: ([row], True))
        output = self.invoke("inventory-show", name)
        self.assertNotIn("\x1b", output)
        self.assertNotIn("\u202e", output)
        self.assertIn("unsafe [31m  name", output)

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
