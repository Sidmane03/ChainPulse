import tempfile
import unittest
from contextlib import chdir, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import duckdb
import httpx
from test_catalog import advisory, archive

from chainpulse import catalog
from chainpulse.__main__ import main


def python_record(key, name="Some_Pkg", **fields):
    return advisory(key, affected=[{"package": {"ecosystem": "PyPI", "name": name},
                                    "versions": ["1.0"]}]) | fields


class PyPICatalogTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.enterContext(chdir(temp.name))
        self.file = Path("all.zip")

    def records(self):
        with duckdb.connect(str(catalog.CATALOGS["PyPI"]), read_only=True) as db:
            return {row["id"]: group for group, row in catalog.lookup(db, {"some-pkg"})}

    def test_independent_refresh_and_withdrawal(self):
        catalog.refresh_catalog(archive(self.file, advisory("npm")))
        original = catalog.CATALOG.read_bytes()
        a = python_record("A", aliases=["shared"])
        b = python_record("B", name="SOME...Pkg", aliases=["shared"])
        c = python_record("C", related=["A"])
        archive(self.file, a, b, c)
        with redirect_stdout(StringIO()):
            self.assertEqual(main(["pypi-refresh", "--archive", str(self.file)]), 0)
        self.assertEqual(self.records(), {"A": "A", "B": "A", "C": "C"})
        meta = catalog.refresh_catalog(archive(self.file, b, c, {"id": "A", "withdrawn": "2026-01-02T00:00:00Z"}),
                                       ecosystem="PyPI")
        self.assertEqual(meta["withdrawn"], 1)
        self.assertEqual(self.records(), {"B": "B", "C": "C"})
        with self.assertRaises(ValueError):
            catalog.refresh_catalog(archive(self.file, advisory("npm")), ecosystem="PyPI")
        self.assertTrue(Path(".chainpulse/pypi.pending").exists())
        self.assertEqual(self.records(), {"B": "B", "C": "C"})
        self.assertEqual(catalog.CATALOG.read_bytes(), original)

    def test_successful_recheck_preserves_collection_time(self):
        payload = archive(self.file, python_record("A")).read_bytes()

        def respond(request):
            self.assertEqual(str(request.url), catalog.EXPORTS["PyPI"])
            if "if-none-match" in request.headers:
                return httpx.Response(304)
            return httpx.Response(200, content=payload, headers={"etag": '"tag"'})

        transport = httpx.MockTransport(respond)
        first = catalog.refresh_catalog(ecosystem="PyPI", transport=transport)
        with patch("chainpulse.catalog.now", return_value="2026-12-26T18:00:00Z"):
            last = catalog.refresh_catalog(ecosystem="PyPI", transport=transport)
        self.assertTrue(last["unchanged"])
        self.assertEqual(first["collected"], last["collected"])
        with duckdb.connect(str(catalog.CATALOGS["PyPI"]), read_only=True) as db:
            self.assertEqual(catalog.metadata(db)["checked"], "2026-12-26T18:00:00Z")

    def test_unreadable_snapshot_can_be_refreshed(self):
        path = catalog.CATALOGS["PyPI"]
        path.parent.mkdir()
        path.write_bytes(b"broken catalog")
        payload = archive(self.file, python_record("A")).read_bytes()

        def respond(request):
            self.assertNotIn("if-none-match", request.headers)
            return httpx.Response(200, content=payload)

        catalog.refresh_catalog(ecosystem="PyPI", transport=httpx.MockTransport(respond))
        self.assertEqual(self.records(), {"A": "A"})
