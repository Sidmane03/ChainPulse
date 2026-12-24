import tempfile
import unittest
from pathlib import Path

import duckdb
import httpx

from chainpulse.live import MAX_BYTES, refresh_live
from chainpulse.sample import IDS, SOURCE, load_demo
from chainpulse.store import latest, read_record, refresh


class LiveTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "live.duckdb"
        self.data = load_demo()
        self.requests = []

    def run_live(self, failure=None):
        def respond(request):
            self.requests.append(str(request.url))
            self.assertEqual(request.method, "GET")
            key = request.url.path.split("/")[-1]
            if key == IDS[1] and failure:
                return failure()
            return httpx.Response(200, json=self.data[key])

        self.requests.clear()
        return refresh_live(self.path, transport=httpx.MockTransport(respond))

    def test_separate_stores_replay_and_withdrawal(self):
        demo = self.path.with_name("demo.duckdb")
        refresh(demo, self.data.__getitem__)
        self.assertEqual(self.run_live()["inserted"], 5)
        self.assertEqual(self.requests, [SOURCE + key for key in IDS])
        self.assertEqual(self.run_live()["unchanged"], 5)
        self.assertEqual(len(self.requests), 5)
        for key in IDS[:2]:
            self.data[key]["modified"] = "2026-11-01T00:00:00Z"
        self.data[IDS[0]].pop("affected")
        self.data[IDS[0]]["withdrawn"] = "2026-11-01T00:00:00Z"
        self.assertEqual(self.run_live()["updated"], 2)
        with duckdb.connect(str(self.path), read_only=True) as db:
            saved = read_record(db, IDS[0])
            if saved is None:
                self.fail("Missing live advisory")
            self.assertIn("withdrawn", saved[0])
        with duckdb.connect(str(demo), read_only=True) as db:
            saved, run = read_record(db, IDS[0]), latest(db)
            if saved is None or run is None:
                self.fail("Missing demo advisory or attempt")
            self.assertNotIn("withdrawn", saved[0])
            self.assertEqual(run["id"], 1)

    def test_failed_responses_never_publish(self):
        def timeout():
            raise httpx.ReadTimeout("simulated")

        first = self.run_live()
        self.data[IDS[0]]["summary"] = "uncommitted"
        failures = {
            "timed out": timeout,
            "302": lambda: httpx.Response(302, headers={"location": "https://example.org"}),
            "404": lambda: httpx.Response(404),
            "429": lambda: httpx.Response(429),
            "invalid JSON": lambda: httpx.Response(200, content=b"{"),
            "exceeds": lambda: httpx.Response(200, content=b"x" * (MAX_BYTES + 1)),
            "unexpected": lambda: httpx.Response(200, json=self.data[IDS[0]]),
        }
        for reason, failure in failures.items():
            with self.subTest(reason=reason):
                run = self.run_live(failure)
                self.assertEqual(run["status"], "failed")
                self.assertIn(reason, run["reason"])
                self.assertEqual(run["failed_id"], IDS[1])
                self.assertEqual((run["checked"], run["failed"], run["updated"]), (2, 1, 0))
                self.assertEqual(self.requests, [SOURCE + key for key in IDS[:2]])
                with duckdb.connect(str(self.path), read_only=True) as db:
                    self.assertEqual(latest(db, success=True), first)
                    saved = read_record(db, IDS[0])
                    if saved is None:
                        self.fail("Failure removed a previously saved record")
                    self.assertNotEqual(saved[0]["summary"], "uncommitted")
