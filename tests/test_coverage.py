import json
import tempfile
import unittest
from contextlib import chdir, redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import duckdb
from test_catalog import advisory, archive
from test_pypi_catalog import python_record

from chainpulse import catalog, report
from chainpulse.__main__ import main


class CoverageTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.enterContext(chdir(temp.name))
        self.enterContext(patch("httpx.Client.send", side_effect=AssertionError("network")))
        self.pins = Path("requirements.txt")
        self.pins.write_text("Some.pkg==1.0.0\nsome_pkg==1.0.0\n", encoding="utf-8-sig")
        self.lock = Path("package-lock.json")
        self.lock.write_text(json.dumps({"lockfileVersion": 3, "packages": {
            "": {}, "node_modules/some-pkg": {"version": "1.0.0"}}}))

    def publish(self, ecosystem, *records):
        catalog.refresh_catalog(archive(Path("all.zip"), *records), ecosystem=ecosystem)

    def test_mixed_cli_history_and_aliases(self):
        self.publish("npm", advisory("A", name="some-pkg"))
        self.publish("PyPI", python_record("A", aliases=["B"]), python_record("B"))
        output = StringIO()
        with redirect_stdout(output):
            self.assertEqual(main(["scan", str(self.lock), "--requirements", str(self.pins), "--json"]), 0)
        first = json.loads(output.getvalue())
        self.assertFalse(first["incomplete"])
        self.assertEqual(first["project_type"], "mixed")
        self.assertEqual(first["inputs"]["PyPI"], str(self.pins.resolve()))
        self.assertEqual(first["coverage_counts"]["PyPI"]["checked"], 1)
        self.assertEqual(first["dependencies"][1]["paths"], ["line 1", "line 2"])
        self.assertEqual({f["ecosystem"]: len(f["sources"]) for f in first["findings"]},
                         {"npm": 1, "PyPI": 2})
        self.assertEqual(first["findings"], report.scan(self.lock, requirements=self.pins)["findings"])
        self.pins.write_text("some-pkg==2.0\n")
        last = report.scan(self.pins)
        self.assertEqual(last["project_id"], first["project_id"])
        self.assertEqual(last["project_type"], "PyPI")
        self.assertFalse(last["findings"])
        self.assertFalse(last["incomplete"])
        with duckdb.connect(str(report.HISTORY), read_only=True) as db:
            saved = dict(db.execute("SELECT scan_id, report FROM scans").fetchall())
        self.assertEqual(json.loads(saved[first["scan_id"]]), first)

    def test_complete_zero_and_incomplete_zero(self):
        self.publish("PyPI", python_record("PYSEC-1", name="other"))
        result = report.scan(requirements=self.pins)
        self.assertFalse(result["incomplete"])
        self.assertEqual(result["findings"], [])
        self.pins.write_text("some-pkg==1.0.0\nunresolved>=2\n--index-url https://secret.invalid\n")
        output = StringIO()
        with redirect_stdout(output):
            self.assertEqual(main(["scan", "--requirements", str(self.pins)]), 0)
        self.assertIn("Incomplete coverage", output.getvalue())
        self.assertIn("Skipped PyPI line 2", output.getvalue())
        partial = report.scan(self.pins)
        self.assertEqual(partial["coverage_counts"]["PyPI"]["skipped"], 2)
        self.assertFalse(partial["findings"])
        self.assertTrue(partial["incomplete"])
        self.assertNotIn("secret", json.dumps(partial))
        self.pins.write_text("# empty\n")
        self.assertTrue(report.scan(self.pins)["incomplete"])

    def test_missing_and_unreadable_catalog(self):
        self.publish("npm", advisory("A", name="some-pkg"))
        errors = StringIO()
        with redirect_stderr(errors):
            self.assertEqual(main(["scan", "requirements.txt"]), 1)
        self.assertIn("pypi-refresh", errors.getvalue())
        for warning in ("No PyPI catalog", "Unreadable PyPI catalog"):
            mixed = report.scan(self.lock, requirements=self.pins)
            self.assertTrue(mixed["incomplete"])
            self.assertEqual(mixed["coverage_counts"]["PyPI"]["unchecked"], 1)
            self.assertIn(warning, "\n".join(report.lines(mixed)))
            self.assertEqual([f["ecosystem"] for f in mixed["findings"]], ["npm"])
            catalog.CATALOGS["PyPI"].write_bytes(b"invalid")

    def test_stale_and_failed_refresh_keep_evidence(self):
        with patch("chainpulse.catalog.now", return_value="2000-01-01T00:00:00Z"):
            self.publish("PyPI", python_record("A"))
        with self.assertRaises(ValueError):
            self.publish("PyPI", advisory("A"))
        result = report.scan(self.pins)
        self.assertTrue(result["incomplete"])
        self.assertEqual(len(result["findings"]), 1)
        text = "\n".join(report.lines(result))
        self.assertIn("Stale PyPI", text)
        self.assertIn("failed", text)
        self.publish("PyPI", python_record("A"))
        self.assertFalse(report.scan(self.pins)["incomplete"])

    def test_uncertainty_counted_separately(self):
        for ecosystem, record in (("npm", advisory("X", name="some-pkg")), ("PyPI", python_record("Y"))):
            affected = record["affected"][0]
            del affected["versions"]
            affected["ranges"] = [{"type": "GIT"}]
            self.publish(ecosystem, record)
        result = report.scan(self.lock, requirements=self.pins)
        self.assertTrue(result["incomplete"])
        self.assertFalse(result["findings"])
        for count in result["coverage_counts"].values():
            self.assertEqual(count, {"versions": 1, "checked": 0, "uncertain": 1,
                                     "unchecked": 0, "skipped": 0})
        self.assertIn("unsupported range type GIT", "\n".join(report.lines(result)))
