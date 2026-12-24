import tempfile
import unittest
from pathlib import Path

import duckdb

from chainpulse.sample import IDS, load_demo
from chainpulse.store import latest, read_record, refresh


class StoreTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "test.duckdb"
        self.data = load_demo()

    def snapshot(self):
        with duckdb.connect(str(self.path), read_only=True) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM advisories").fetchone(), (5,))
            self.assertIsNotNone(latest(db))
            self.assertEqual(latest(db), latest(db, success=True))
            records = []
            for key in IDS:
                record = read_record(db, key)
                if record is None:
                    self.fail(f"Missing saved advisory {key}")
                records.append(record)
            return records

    def test_replay_and_timestamp_ties(self):
        def run():
            result = refresh(self.path, self.data.__getitem__)
            self.assertEqual(result["status"], "success", result)
            return result["inserted"], result["updated"], result["unchanged"]

        self.assertEqual(run(), (5, 0, 0))
        before = self.snapshot()
        self.data = {k: dict(reversed(list(v.items()))) for k, v in self.data.items()}
        self.assertEqual(run(), (0, 0, 5))
        self.assertEqual(self.snapshot(), before)

        for key in IDS[:2]:
            self.data[key].update(summary="Simulated change", modified=self.data[IDS[0]]["modified"])
        self.assertEqual(run(), (0, 2, 3))
        after = self.snapshot()
        self.assertEqual(after[2:], before[2:])
        self.assertEqual([row[0] for row in after], list(self.data.values()))
        self.assertEqual(run(), (0, 0, 5))
        self.assertEqual(self.snapshot(), after)
