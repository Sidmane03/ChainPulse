import json
import tempfile
import threading
import unittest
from contextlib import chdir
from email.message import Message
from io import BytesIO
from pathlib import Path
from unittest.mock import Mock, patch

import httpx

from chainpulse import dashboard, dashboard_demo, history, report
from examples.coverage_demo import prepare


class DashboardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.demo = dashboard_demo.build()

    def setUp(self):
        self.enterContext(chdir(self.enterContext(tempfile.TemporaryDirectory())))
        self.server = self.enterContext(dashboard.Dashboard(0, self.demo, False))
        worker = threading.Thread(target=self.server.serve_forever, args=(0.02,), daemon=True)
        worker.start()
        self.addCleanup(worker.join)
        self.addCleanup(self.server.shutdown)
        self.origin = "http://" + self.server.host
        self.client = self.enterContext(httpx.Client(base_url=self.origin, trust_env=False))
        self.headers = {"Origin": self.origin}

    def test_demo_and_assets(self):
        for path in ("/", "/app.js", "/style.css"):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200)
            self.assertIn("frame-ancestors 'none'", response.headers["content-security-policy"])
        demo = self.client.get("/data").json()
        self.assertTrue(demo["demo"])
        self.assertEqual(len(demo["scans"]), 3)
        self.assertFalse(report.HISTORY.exists())
        first = self.client.get("/data", params={"demo": 1, "scan": demo["scans"][0]["scan_id"]})
        self.assertEqual(len(first.json()["report"]["findings"]), 7)
        self.assertTrue(self.client.get("/data?project=").json()["demo"])

    def test_demo_does_not_use_working_directory_or_database(self):
        with (patch("os.chdir", side_effect=AssertionError("changed working directory")),
              patch("duckdb.connect", side_effect=AssertionError("opened database"))):
            scans = dashboard_demo.build()
        self.assertEqual([len(row["findings"]) for row in scans], [7, 8, 8])
        self.assertFalse(report.HISTORY.exists())

    def test_ambiguous_or_invalid_uploads_do_not_write_history(self):
        headers = self.headers | {"Content-Type": "application/json"}
        for body in (b'{"project":"private","project":"other","requirements.txt":"lib==1"}',
                     b'{"project":"bad\xff","requirements.txt":"lib==1"}',
                     br'{"project":"\ud800","requirements.txt":"lib==1"}'):
            response = self.client.post("/scan", headers=headers, content=body)
            self.assertEqual(response.status_code, 400)
            self.assertNotIn("private", response.text)
        self.assertFalse(report.HISTORY.exists())

    def test_database_diagnostic_omits_private_data(self):
        with (patch("chainpulse.report.scan_inputs", side_effect=OSError("private path")),
              self.assertLogs("chainpulse.dashboard", level="WARNING") as logs):
            response = self.client.post("/scan", headers=self.headers, json={
                "project": "private name", "requirements.txt": "private==1"})
        self.assertEqual(response.status_code, 503)
        self.assertIn("OSError", logs.output[0])
        self.assertNotIn("private", str(logs.output) + response.text)

    def test_rejects_ambiguous_or_incomplete_request_bodies(self):
        for extra, value in (("Content-Length", "4"), ("Transfer-Encoding", "chunked"), (None, None)):
            handler = Mock(headers=Message(), rfile=BytesIO(b"{}"))
            handler.headers["Content-Length"] = "4"
            if extra:
                handler.headers[extra] = value
            dashboard.Handler.do_POST(handler)
            self.assertEqual(handler.send.call_args.args[1], 400)
            handler.allowed.assert_not_called()

    def test_no_filesystem_or_cross_origin_access(self):
        self.assertEqual(self.client.get("/README.md").status_code, 404)
        self.assertEqual(self.client.get("/data", headers={"Host": "unrelated.test"}).status_code, 403)
        self.assertEqual(self.client.post("/scan", json={}).status_code, 403)
        self.assertEqual(self.client.post("/scan", headers={"Origin": "https://unrelated.test"},
                                          json={}).status_code, 403)
        self.assertEqual(self.client.post("/scan", headers=self.headers, content="text").status_code, 403)
        for payload in ({"project": "x", "path": "../secrets"}, {"project": " ", "requirements.txt": "x"},
                        {"project": "x", "package-lock.json": "{"}, {"project": "x", "requirements.txt": 1}):
            self.assertEqual(self.client.post("/scan", headers=self.headers, json=payload).status_code, 400)
        self.assertFalse(report.HISTORY.exists())

    def test_real_scan_coverage_persistence_and_demo_isolation(self):
        prepare()
        lock = {"lockfileVersion": 3, "packages": {"": {}, "node_modules/demo-lib": {"version": "1.0.0"}}}
        project = "Atlas Checkout"
        for pins in ("demo.lib==1.0", "demo.lib>=1.0", "demo.lib==2.0"):
            with patch("tempfile.TemporaryDirectory", side_effect=AssertionError("wrote upload")):
                saved = self.client.post("/scan", headers=self.headers, json={
                    "project": project, "requirements.txt": "\ufeff" + pins, "package-lock.json": json.dumps(lock)})
            self.assertEqual(saved.status_code, 200, saved.text)
        latest = self.client.get("/data", params=saved.json()).json()
        self.assertFalse(latest["demo"])
        self.assertEqual(len(latest["report"]["findings"]), 1)
        self.assertEqual(latest["report"]["inputs"]["PyPI"], "requirements.txt")
        self.assertEqual(len(latest["scans"][-1]["changes"]["gone"]), 1)
        self.assertEqual(len(history.read(project)), 3)
        self.assertFalse(Path("package-lock.json").exists())
        self.assertEqual(len(self.client.get("/data?demo=1").json()["report"]["findings"]), 8)
        self.assertEqual(self.client.get("/data?project=x&scan=missing").status_code, 400)

    def test_watchlist_route_demo_and_filters(self):
        resp = self.client.get("/watchlist", params={"demo": 1})
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertTrue(body["demo"])
        self.assertEqual(body["meta"]["counts"]["packages"], 6)
        self.assertEqual(body["meta"]["counts"]["findings"], 5)
        filtered = self.client.get("/watchlist", params={"demo": 1, "category": "agent", "ecosystem": "PyPI"}).json()
        self.assertEqual({f["package"] for f in filtered["findings"]}, {"demo-http-client", "demo-agent-kit"})
        self.assertEqual(self.client.get("/watchlist", params={"demo": 1, "since": "invalid"}).status_code, 400)
