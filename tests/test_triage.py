import json
import tempfile
import unittest
from contextlib import chdir
from pathlib import Path
from unittest.mock import patch

import duckdb
from test_catalog import advisory, archive

from chainpulse import feeds, triage
from chainpulse.catalog import refresh_catalog
from chainpulse.report import HISTORY, lines, scan
from chainpulse.store import now

A, B, C, D, E = [f"CVE-2025-000{i}" for i in range(1, 6)]
HIGH = "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H"
MODERATE = "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:L/A:N"
ZERO = "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:N"


def record(key, cve, vector=None, aliases=()):
    result = advisory(key, aliases=[cve, *aliases])
    if vector:
        result["severity"] = [{"type": "CVSS_V3", "score": vector}]
    return result


class TriageTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.enterContext(chdir(temp.name))
        self.enterContext(patch("httpx.Client.send", side_effect=AssertionError("network")))
        self.path = Path("package-lock.json")
        self.path.write_text(json.dumps({"lockfileVersion": 3, "packages": {
            "": {}, "node_modules/widget": {"version": "1.0.0"}}}))
        self.date = now()
        self.file = Path("data")
        self.file.write_text(json.dumps({"dateReleased": self.date, "count": 1,
                                         "vulnerabilities": [{"cveID": C}]}))
        feeds.refresh("kev", self.file)

    def publish(self, *records):
        refresh_catalog(archive(Path("test.zip"), *records))

    def scores(self, data):
        self.file.write_text(f"#model_version:test,score_date:{self.date}\ncve,epss,percentile\n" +
                             "".join(f"{cve},{p},0.5\n" for cve, p in data.items()))
        feeds.refresh("epss", self.file)

    def test_single_change_replay_history_and_no_cve(self):
        self.publish(record("one", A, MODERATE), record("two", B, HIGH), record("three", C),
                     advisory("MAL-2025-1000", database_specific={
                         "malicious-packages-origins": [{"source": "Example reporter"}]}))
        self.scores({A: 0.35, B: 0.002})
        first = scan(self.path)
        self.assertFalse(first["incomplete"])
        self.assertEqual(first["findings"], scan(self.path)["findings"])
        self.assertEqual([i["priority"] for i in first["findings"]],
                         ["Malicious", "Known exploited", "High", "Low"])
        self.assertIsNone(first["findings"][0]["driver"]["cve"])
        text = "\n".join(lines(first))
        for expected in ("OpenSSF", "Example reporter", "No CVE", "CVSS unknown", "6.5", "9.8", self.date):
            self.assertIn(expected, text)
        self.scores({A: 0.35, B: 0.34})
        self.assertEqual([i["driver"]["cve"] for i in scan(self.path)["findings"]], [None, C, B, A])
        with duckdb.connect(str(HISTORY), read_only=True) as db:
            saved, = db.execute("SELECT report FROM scans WHERE scan_id=?", [first["scan_id"]]).fetchall()[0]
        self.assertEqual(first, json.loads(saved))

    def test_group_signal_provenance(self):
        self.publish(record("one", A, MODERATE, ["shared"]), record("two", B, HIGH, ["shared"]),
                     record("another", A, ZERO), advisory("MAL-2025-9", name="other", aliases=[A]),
                     advisory("unmatched", aliases=[A, C], affected=[{
                         "package": {"ecosystem": "npm", "name": "widget"}, "versions": ["2.0.0"]}]))
        self.scores({A: 0.35, B: 0.002})
        item, = scan(self.path)["findings"]
        self.assertEqual(item["priority"], "High")
        self.assertEqual(item["driver"]["cvss"]["source"], "one")
        self.assertEqual(item["driver"]["cvss"]["score"], 6.5)
        self.assertEqual([row["cve"] for row in item["evidence"]], [A, B])
        self.assertEqual(item["evidence"][1]["cvss"]["score"], 9.8)
        self.assertEqual(item["evidence"][0]["score_date"], self.date)
        self.assertEqual(item["evidence"][0]["kev_date"], self.date)
        self.assertFalse(item["evidence"][0]["kev"])

    def test_boundaries_zero_unknown_and_ties(self):
        self.publish(*(record(key, key, ZERO) for key in (E, D, C, B, A)), record("bad", "CVE-2025-0006", "bad"))
        self.scores({A: 0.1, B: 0.01, C: 0, D: 0.11, E: 0.11, "CVE-2025-0006": 0})
        rows = scan(self.path)["findings"]
        self.assertEqual([i["group"] for i in rows], [C, D, E, A, B, "CVE-2025-0006"])
        self.assertEqual([i["priority"] for i in rows],
                         ["Known exploited", "High", "High", "High", "Medium", "Low"])
        self.assertEqual(rows[0]["driver"]["cvss"]["score"], 0)
        self.assertEqual(rows[-1]["driver"]["epss"], 0)
        self.assertIsNone(rows[-1]["driver"]["cvss"])

    def test_failure_before_and_after_first_snapshot(self):
        self.publish(record("first", A), record("second", B))
        with self.assertRaises(ValueError):
            feeds.refresh("epss", self.file)
        missing = scan(self.path)
        self.assertTrue(missing["incomplete"])
        self.assertIsNone(missing["findings"][0]["driver"]["epss"])
        self.assertIn("EPSS unknown", "\n".join(lines(missing)))
        self.scores({B: 0.2})
        self.file.write_text("broken")
        with self.assertRaises(ValueError):
            feeds.refresh("epss", self.file)
        stale = scan(self.path)
        self.assertTrue(stale["incomplete"])
        self.assertIn("failed", "\n".join(lines(stale)))
        self.assertEqual(stale["findings"][0]["driver"]["epss"], 0.2)
        self.assertEqual(stale["findings"][1]["priority"], "Review")

    def test_severity_versions_and_package_override(self):
        src = record("source", A, HIGH)
        override = {"severity": [
            {"type": "CVSS_V2", "score": "AV:N/AC:L/Au:N/C:P/I:P/A:P"},
            {"type": "CVSS_V4", "score": "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:N/SI:N/SA:N"}]}
        v2, v4 = triage.severity(src, override)
        self.assertEqual(v2["version"], "2.0")
        self.assertEqual(v4["version"], "4.0")
        self.assertEqual(v2["score"], 7.5)
        src["affected"][0].update(override)
        self.publish(src)
        self.assertEqual(scan(self.path)["findings"][0]["driver"]["cvss"], v4)
