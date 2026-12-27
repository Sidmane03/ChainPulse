import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import duckdb
import httpx

from chainpulse.catalog import EXPORT, lookup, refresh_catalog


def advisory(key, name="widget", **other):
    return {"id": key, "modified": "2026-01-01T00:00:00Z",
            "affected": [{"package": {"name": name, "ecosystem": "npm"},
                          "versions": ["1.0.0"]}], **other}


def archive(path, *rows):
    with zipfile.ZipFile(path, "w") as output:
        for row in rows:
            output.writestr(row["id"] + ".json", json.dumps(row))
    return path


class CatalogTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = Path(temp.name) / "npm.duckdb"
        self.file = self.db.with_suffix(".zip")

    def records(self):
        with duckdb.connect(str(self.db), read_only=True) as db:
            return {r["id"]: group for group, r in lookup(db, {"widget"})}

    def test_explicit_transitive_aliases_and_removal(self):
        a = advisory("A", aliases=["X"])
        b = advisory("B", "another", aliases=["X", "Y"])
        c = advisory("C", aliases=["Y"])
        related = advisory("D", related=["A"])
        refresh_catalog(archive(self.file, a, b, c, related), path=self.db)
        self.assertEqual(self.records(), {"A": "A", "C": "A", "D": "D"})
        withdrawal = {"id": "B", "withdrawn": "2026-01-02T00:00:00Z"}
        meta = refresh_catalog(archive(self.file, a, withdrawal, c), path=self.db)
        self.assertEqual((meta["active"], meta["withdrawn"]), (2, 1))
        self.assertEqual(self.records(), {"A": "A", "C": "C"})
        refresh_catalog(archive(self.file, withdrawal), path=self.db)
        self.assertEqual(self.records(), {})

    def test_bad_archive_cannot_replace_good_catalog(self):
        refresh_catalog(archive(self.file, advisory("A")), path=self.db)
        for invalid in (b"", b"damaged"):
            self.file.write_bytes(invalid)
            with self.assertRaises(ValueError):
                refresh_catalog(self.file, path=self.db)
            self.assertEqual(self.records(), {"A": "A"})

    def test_conditional_refresh_and_error(self):
        payload = archive(self.file, advisory("A")).read_bytes()
        requests = []

        def respond(request):
            requests.append(request)
            return {1: httpx.Response(200, content=payload, headers={"etag": '"test"'}),
                    2: httpx.Response(304), 3: httpx.Response(503)}[len(requests)]

        transport = httpx.MockTransport(respond)
        self.assertEqual(refresh_catalog(path=self.db, transport=transport)["active"], 1)
        self.assertTrue(refresh_catalog(path=self.db, transport=transport)["unchanged"])
        self.assertEqual(str(requests[0].url), EXPORT)
        self.assertEqual(requests[1].headers["if-none-match"], '"test"')
        with self.assertRaises(ValueError):
            refresh_catalog(path=self.db, transport=transport)
        self.assertEqual(self.records(), {"A": "A"})

    def test_bad_shape_or_oversize_preserves_snapshot_and_marks_refresh(self):
        refresh_catalog(archive(self.file, advisory("A")), path=self.db)
        with self.assertRaises(ValueError):
            refresh_catalog(archive(self.file, advisory("B", affected={})), path=self.db)
        transport = httpx.MockTransport(lambda _: httpx.Response(200, content=b"x" * 65537))
        with patch("chainpulse.catalog.MAX_ARCHIVE", 65536), self.assertRaisesRegex(ValueError, "exceeds"):
            refresh_catalog(path=self.db, transport=transport)
        self.assertEqual(self.records(), {"A": "A"})
        self.assertTrue(self.db.with_suffix(".pending").is_file())
        refresh_catalog(archive(self.file, advisory("B")), path=self.db)
        self.assertFalse(self.db.with_suffix(".pending").exists())
        self.assertEqual(self.records(), {"B": "B"})
