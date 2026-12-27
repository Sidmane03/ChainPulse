import json
import tempfile
import unittest
from contextlib import chdir, redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import duckdb
from test_catalog import advisory, archive

from chainpulse.__main__ import main
from chainpulse.catalog import refresh_catalog
from chainpulse.report import HISTORY, scan

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "package-lock.json"


class ReportTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.enterContext(chdir(temp.name))
        self.path = Path("package-lock.json")
        self.lock = {"lockfileVersion": 3, "packages": {
            "": {}, "node_modules/widget": {"version": "1.0.0"},
            "node_modules/o/node_modules/widget": {"version": "1.0.0"},
            "node_modules/@example/x": {"version": "2.0.0"},
        }}
        self.save()

    def save(self):
        self.path.write_text(json.dumps(self.lock), encoding="utf-8")

    def publish(self, *rows):
        refresh_catalog(archive(Path("all.zip"), *rows))

    def test_groups_and_immutable_observations(self):
        a = advisory("A", aliases=["X"])
        b = advisory("B", aliases=["X"])
        c = advisory("C", related=["A"])
        d = advisory("D", name="unrelated", aliases=["X"])
        self.publish(a, b, c, d)
        first = scan(self.path)
        self.assertEqual(len(first["findings"]), 2)
        self.assertEqual([s["id"] for s in first["findings"][0]["sources"]], ["A", "B"])
        self.assertFalse(first["incomplete"])
        self.assertEqual(first["dependencies"][0]["matches"], 0)
        self.assertEqual(len(first["dependencies"][1]["paths"]), 2)
        self.publish(a, {"id": "B", "withdrawn": "2026-01-02T00:00:00Z"}, c)
        second = scan(self.path)
        self.assertEqual([s["id"] for s in second["findings"][0]["sources"]], ["A"])
        self.lock["packages"]["node_modules/widget"]["version"] = "2.0.0"
        self.save()
        third = scan(self.path)
        self.assertEqual(first["project_id"], third["project_id"])
        self.assertNotEqual(first["scan_id"], third["scan_id"])
        self.assertEqual(len(third["dependencies"]), 3)
        with duckdb.connect(str(HISTORY), read_only=True) as db:
            rows = db.execute("SELECT scan_id, report FROM scans").fetchall()
        self.assertEqual(len(rows), 3)
        self.assertEqual(json.loads(dict(rows)[first["scan_id"]]), first)

    def test_gaps_and_privacy(self):
        self.publish(advisory("E", affected=[{"package": {"ecosystem": "npm", "name": "widget"},
                                               "ranges": [{"type": "GIT"}]}]))
        self.lock["packages"]["node_modules/private"] = {
            "version": "1.2.3", "resolved": "https://secret@private.test/pkg"}
        self.save()
        report = scan(self.path, project="demo")
        self.assertEqual(report["project_id"], "demo")
        self.assertTrue(report["incomplete"])
        self.assertIn("unsupported range", json.dumps(report))
        self.assertNotIn("secret", json.dumps(report))
        self.assertEqual(len(report["skipped"]), 1)
        self.assertEqual(report["findings"], [])

    def test_cli_demo_and_missing_catalog(self):
        errors = StringIO()
        with redirect_stderr(errors):
            self.assertEqual(main(["scan", str(EXAMPLE)]), 1)
        self.assertIn("npm-refresh", errors.getvalue())
        self.assertFalse(HISTORY.exists())
        output = StringIO()
        with patch("httpx.Client.send", side_effect=AssertionError("network")), redirect_stdout(output):
            self.assertEqual(main(["scan", str(EXAMPLE), "--demo", "--json"]), 0)
        report = json.loads(output.getvalue())
        self.assertEqual(len(report["findings"]), 3)
        self.assertEqual(len(report["dependencies"]), 4)
        self.assertTrue(report["incomplete"])
        self.assertFalse(any(f["version"] == "4.17.21" for f in report["findings"]))

    def test_ambiguous_or_oversize_lockfile_never_becomes_a_baseline(self):
        self.path.write_text('{"lockfileVersion":3,"packages":{"":{},'
                             '"node_modules/widget":{"version":"1.0.0","version":"2.0.0"}}}')
        with self.assertRaisesRegex(ValueError, "Duplicate JSON key"):
            scan(self.path, demo=True)
        with patch("chainpulse.report.INPUT_LIMIT", 10), self.assertRaisesRegex(ValueError, "exceeds"):
            scan(self.path, demo=True)
        self.assertFalse(HISTORY.exists())

    def test_scoped_range_and_fixed_boundary(self):
        self.publish(advisory("A", affected=[{
            "package": {"ecosystem": "npm", "name": "@example/x"},
            "ranges": [{"type": "SEMVER", "events": [
                {"introduced": "2.0.0"}, {"fixed": "2.1.0"}]}]}]))
        self.assertEqual(scan(self.path)["findings"][0]["package"], "@example/x")
        self.lock["packages"]["node_modules/@example/x"]["version"] = "2.1.0"
        self.save()
        self.assertEqual(scan(self.path)["findings"], [])
