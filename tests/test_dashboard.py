import json
import tempfile
import threading
import unittest
from contextlib import chdir
from pathlib import Path

import httpx

from chainpulse import dashboard, history, report
from examples.coverage_demo import prepare
from examples.dashboard_demo import build


class DashboardTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.demo = build()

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
            saved = self.client.post("/scan", headers=self.headers, json={
                "project": project, "requirements.txt": pins, "package-lock.json": json.dumps(lock)})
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
