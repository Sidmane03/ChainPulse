"""Exercise recovery on real files, including an abruptly terminated writer."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import duckdb

from chainpulse import store
from chainpulse.sample import IDS, load_demo


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "sample.duckdb"
        self.data = load_demo()

    def change_two(self):
        for key in IDS[:2]:
            self.data[key].update(summary="Simulated advisory edit", modified="2026-11-01T00:00:00Z")

    def snapshot(self):
        with duckdb.connect(str(self.path), read_only=True) as db:
            return (store.latest(db, success=True),
                    db.execute("SELECT * FROM advisories ORDER BY id").fetchall())

    def test_failed_first_import_and_retry(self):
        def fail(key):
            if key == IDS[1]:
                raise ValueError("simulated missing record")
            return self.data[key]

        result = store.refresh(self.path, fail)
        self.assertEqual((result["checked"], result["failed"], result["inserted"]), (2, 1, 0))
        self.assertEqual(self.snapshot(), (None, []))
        self.assertEqual(store.refresh(self.path, self.data.__getitem__)["inserted"], 5)

    def test_rollback_even_after_writes(self):
        store.refresh(self.path, self.data.__getitem__)
        original = self.snapshot()
        self.change_two()
        publish = store._publish

        def abort(db, run_id, staged):
            publish(db, run_id, staged)
            raise RuntimeError("simulated pre-commit error")

        with patch.object(store, "_publish", abort):
            failed = store.refresh(self.path, self.data.__getitem__)
        self.assertEqual((failed["status"], failed["checked"], failed["updated"]), ("failed", 5, 0))
        self.assertEqual(self.snapshot(), original)
        self.assertEqual(store.refresh(self.path, self.data.__getitem__)["updated"], 2)

    def test_crash_after_one_read_and_convergence(self):
        store.refresh(self.path, self.data.__getitem__)
        original = self.snapshot()
        child = """
import os, sys
from pathlib import Path
from chainpulse.store import refresh
from chainpulse.sample import IDS, load_demo

def read(key):
    if key == IDS[1]:
        os._exit(37)
    return load_demo()[key] | {"summary": "Simulated advisory edit", "modified": "2026-11-01T00:00:00Z"}

refresh(Path(sys.argv[1]), read)
"""
        result = subprocess.run([sys.executable, "-c", child, str(self.path)],
                                cwd=Path(__file__).resolve().parents[1], timeout=20, check=False)
        self.assertEqual(result.returncode, 37)
        self.assertEqual(self.snapshot(), original)
        with duckdb.connect(str(self.path), read_only=True) as db:
            pending = store.latest(db)
            if pending is None:
                self.fail("Missing attempt after crash")
            self.assertEqual(pending["status"], "running")
        self.change_two()
        retry = store.refresh(self.path, self.data.__getitem__)
        self.assertEqual((retry["updated"], retry["unchanged"], retry["checked"]), (2, 3, 5))
        clean = self.path.with_name("clean.duckdb")
        store.refresh(clean, self.data.__getitem__)
        with duckdb.connect(str(clean), read_only=True) as db:
            expected = db.execute("SELECT id, body FROM advisories ORDER BY id").fetchall()
        self.assertEqual([row[:2] for row in self.snapshot()[1]], expected)
        self.assertEqual(store.refresh(self.path, self.data.__getitem__)["unchanged"], 5)
        with duckdb.connect(str(self.path), read_only=True) as db:
            interrupted = store.latest(db, success=False)
            if interrupted is None:
                self.fail("Missing interruption history")
            self.assertEqual(interrupted["status"], "interrupted")
            self.assertEqual(db.execute("SELECT count(*) FROM runs").fetchone(), (4,))

    def test_competing_writer_cannot_repair_active_run(self):
        def read(key):
            if key == IDS[0]:
                result = subprocess.run(
                    [sys.executable, "-m", "chainpulse"], cwd=self.path.parent,
                    env={**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[1])},
                    capture_output=True, timeout=20, check=False,
                )
                outcomes.append(result.returncode)
            return self.data[key]

        outcomes = []
        path = self.path.parent / ".chainpulse" / "demo.duckdb"
        self.assertEqual(store.refresh(path, read)["status"], "success")
        self.assertEqual(outcomes, [1])
        with duckdb.connect(str(path), read_only=True) as db:
            self.assertIsNone(store.latest(db, success=False))
