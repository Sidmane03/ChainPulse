import gzip
import json
import tempfile
import unittest
from contextlib import chdir, redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path

import duckdb
import httpx

from chainpulse.__main__ import main
from chainpulse.feeds import URLS, lookup, refresh

DATE = "2024-02-01T01:00:00Z"
CVE = "CVE-2024-1234"
HEADER = f"#model_version:test,score_date:{DATE}\ncve,epss,percentile\n"
KEV = {"dateReleased": DATE, "count": 1, "vulnerabilities": [{"cveID": CVE}]}


class FeedTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.enterContext(chdir(temp.name))
        self.file = Path("feed")

    def test_independent_bulk_refresh_and_zero(self):
        def respond(request):
            if str(request.url) == URLS["kev"]:
                return httpx.Response(200, json=KEV)
            if str(request.url) == URLS["epss"]:
                return httpx.Response(302, headers={"location": "/daily.csv.gz"})
            self.assertEqual(request.url.path, "/daily.csv.gz")
            return httpx.Response(200, content=gzip.compress(
                (HEADER + f"{CVE},0,0.1\nCVE-2024-2222,1,1\n").encode()))

        for feed in URLS:
            refresh(feed, transport=httpx.MockTransport(respond))
        meta, values = lookup("epss", [CVE, "CVE-2024-9999"])
        self.assertEqual(meta["count"], 2)
        self.assertEqual(meta["date"], DATE)
        self.assertIn("Stale", str(meta["warnings"]))
        self.assertEqual(values, {CVE: 0})
        self.assertEqual(lookup("kev", [CVE])[1], {CVE: 1})
        self.assertEqual(lookup("epss", [CVE], demo=True)[1], {})

    def test_cli_failed_update_and_recovery(self):
        args = ["kev-refresh", "--file", str(self.file)]
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            self.assertEqual(main(args), 1)
            self.assertIsNone(lookup("kev", [CVE])[0]["date"])
            self.file.write_text(json.dumps(KEV))
            self.assertEqual(main(args), 0)
            self.file.write_text(json.dumps(KEV | {"count": 2}))
            self.assertEqual(main(args), 1)
            meta, values = lookup("kev", [CVE])
            self.assertIn("failed", str(meta["warnings"]))
            self.assertEqual(values, {CVE: 1})
            self.file.write_text(json.dumps(KEV))
            self.assertEqual(main(args), 0)
            self.assertFalse(lookup("kev", [CVE])[0]["warnings"])

    def test_invalid_epss_preserves_snapshot(self):
        data = HEADER + f"{CVE},0.34,0.9\n"
        self.file.write_text(data)
        refresh("epss", self.file)
        for bad in (data + f"{CVE},0.9,0.9\n", data.replace("0.34", "nan"),
                    data.replace("0.34", "1.1"), data.replace(CVE, "widget"),
                    data.replace(DATE, "invalid"), HEADER):
            self.file.write_text(bad)
            with self.assertRaises((ValueError, duckdb.Error)):
                refresh("epss", self.file)
        self.file.write_bytes(gzip.compress(data.encode())[:-5])
        with self.assertRaises(ValueError):
            refresh("epss", self.file)
        self.assertEqual(lookup("epss", [CVE])[1], {CVE: 0.34})

    def test_empty_metadata_is_unknown(self):
        self.file.write_text(json.dumps(KEV))
        refresh("kev", self.file)
        with duckdb.connect(".chainpulse/kev.duckdb") as db:
            db.execute("DELETE FROM snapshot")
        meta, values = lookup("kev", [CVE])
        self.assertIsNone(meta["date"])
        self.assertIn("Unreadable", str(meta["warnings"]))
        self.assertFalse(values)

    def test_reject_unexpected_redirect_or_http_error(self):
        for status in (302, 503):
            transport = httpx.MockTransport(lambda req, status=status: httpx.Response(
                status, headers={"location": "https://unrelated.invalid/"}))
            with self.assertRaises(ValueError):
                refresh("epss", transport=transport)
        self.assertIn("failed", str(lookup("epss", [CVE])[0]["warnings"]))
