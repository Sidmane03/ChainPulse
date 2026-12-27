import json
import tempfile
import unittest
from contextlib import chdir
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

import duckdb
import httpx

from chainpulse import inventory


class InventoryTests(unittest.TestCase):
    def setUp(self):
        root = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(chdir(root))
        self.enterContext(patch("chainpulse.inventory.time.sleep"))
        self.path = inventory.store_path()
        self.sample = json.loads(inventory.SAMPLE.read_text(encoding="utf-8"))["servers"]
        self.calls = []

    def sync(self, *pages, **kwargs):
        responses = iter(pages)

        def respond(request):
            self.assertEqual(str(request.url).split("?")[0], inventory.OFFICIAL)
            self.assertEqual(request.url.params["version"], "latest")
            self.assertNotIn("authorization", request.headers)
            self.calls.append(request.url.params)
            page = next(responses)
            if isinstance(page, BaseException):
                raise page
            if isinstance(page, httpx.Response):
                return page
            return httpx.Response(200, json=page)

        return inventory.refresh_official(transport=httpx.MockTransport(respond), **kwargs)

    def page(self, *rows, cursor=None):
        return {"servers": list(rows), "metadata": {"count": len(rows), "nextCursor": cursor}}

    def checkpoint(self):
        return inventory.summary(self.path)["checkpoints"]

    def test_pagination_overlap_and_incremental_status(self):
        first, second = self.sample[:2]
        pages = self.page(first, cursor="a/b:+"), self.page(first, second)
        self.assertEqual(self.sync(*pages)["items_inserted"], 2)
        self.assertNotIn("updated_since", self.calls[0])
        self.assertEqual(self.calls[1]["cursor"], "a/b:+")
        original = inventory.show(self.path, "demo.example/notes")
        run = self.sync(*pages)
        self.assertEqual((run["items_updated"], run["items_unchanged"]), (0, 2))
        self.assertEqual(original["listings"], inventory.show(self.path, original["project_id"])["listings"])
        for call in self.calls[2:]:
            self.assertEqual(call["updated_since"], "2026-01-02T11:59:00Z")

        stamp = "2026-01-03T10:00:00Z"
        first["_meta"][inventory.OFFICIAL_META].update(
            status="deprecated", statusChangedAt=stamp, updatedAt=stamp
        )
        self.assertEqual(self.sync(self.page(first))["items_updated"], 1)
        self.assertEqual(self.sync(self.page(first))["items_updated"], 0)
        current = inventory.show(self.path, original["project_id"])
        self.assertEqual(original["first_seen_at"], current["first_seen_at"])
        listing = current["listings"][0]
        self.assertEqual(listing["lifecycle_status"], "deprecated")
        self.assertEqual(listing["status_changed_at"], stamp)
        self.assertEqual(listing["source_published_at"], "2026-01-01T00:00:00Z")
        self.assertNotEqual(listing["collected_at"], stamp)
        self.assertTrue(listing["is_latest"])
        self.assertEqual(self.checkpoint()[0]["updated_since"], stamp)

    def test_slow_pagination_cannot_skip_changes_behind_cursor(self):
        first, second = self.sample[:2]
        second["_meta"][inventory.OFFICIAL_META]["updatedAt"] = "2026-01-03T01:10:00Z"
        with patch.object(inventory, "now", return_value="2026-01-03T01:00:00Z"):
            self.sync(self.page(first, cursor="next"), self.page(second))
        self.assertEqual(self.checkpoint()[0]["updated_since"], "2026-01-03T01:00:00Z")
        first["_meta"][inventory.OFFICIAL_META]["updatedAt"] = "2026-01-03T01:02:00Z"
        self.assertEqual(self.sync(self.page(first, second))["items_updated"], 1)
        self.assertEqual(self.calls[-1]["updated_since"], "2026-01-03T00:59:00Z")

    def test_replayed_older_version_cannot_undo_deprecation_or_reassign_repo(self):
        row = self.sample[1]
        self.sync(self.page(row))
        saved = inventory.show(self.path, "demo.example/weather")
        row["_meta"][inventory.OFFICIAL_META].update(
            status="active", updatedAt="2026-01-02T12:59:30+01:00"
        )
        row["server"]["repository"]["url"] = "https://github.com/example/old"
        run = self.sync(self.page(row))
        self.assertEqual((run["items_updated"], run["items_unchanged"]), (0, 1))
        self.assertEqual(inventory.show(self.path, saved["project_id"]), saved)
        self.assertEqual(self.checkpoint()[0]["updated_since"], "2026-01-02T12:00:00Z")

    def test_interruption_truncation_and_retry(self):
        first, second, third = self.sample[:3]
        self.sync(self.page(first))
        before = self.checkpoint()
        second["_meta"][inventory.OFFICIAL_META]["updatedAt"] = "2026-01-03T00:00:00Z"
        page = self.page(second, cursor="more")
        with self.assertRaises(KeyboardInterrupt):
            self.sync(page, KeyboardInterrupt())
        self.assertEqual(self.checkpoint(), before)
        self.assertIsNone(inventory.show(self.path, "demo.example/weather"))
        run = self.sync(page, httpx.Response(429, headers={"Retry-After": "12"}))
        self.assertIn("Retry-After 12s", run["warnings"][0])
        self.assertEqual(self.checkpoint(), before)
        self.assertEqual(self.sync(page, max_pages=1)["status"], "truncated")
        self.assertEqual(self.checkpoint(), before)
        with duckdb.connect(str(self.path)) as db:
            db.execute("INSERT INTO collector_runs(source_name, status) VALUES ('official', 'running')")
        run = self.sync(page, self.page(third))
        self.assertEqual(run["status"], "success")
        self.assertEqual(inventory.summary(self.path)["listings"], 3)
        self.assertEqual(self.checkpoint()[0]["updated_since"], "2026-01-03T00:00:00Z")
        with duckdb.connect(str(self.path), read_only=True) as db:
            self.assertEqual(db.execute(
                "SELECT count(*) FROM collector_runs WHERE status='interrupted'"
            ).fetchone(), (2,))

    def test_rollback_after_writes_and_no_writer_during_fetch(self):
        self.sync(self.page(self.sample[0]))
        before = self.checkpoint()
        original = inventory.upsert_listings

        def broken(db, rows, stamp):
            original(db, rows, stamp)
            raise duckdb.Error("mid-transaction failure")

        def fetch(_):
            with duckdb.connect(str(self.path), read_only=True) as db:
                self.assertEqual(db.execute("SELECT count(*) FROM projects").fetchone(), (1,))
            return [inventory.parse_server(self.sample[1])], True

        with patch.object(inventory, "upsert_listings", broken):
            self.assertEqual(inventory.collect(self.path, "official", fetch)["status"], "failed")
        self.assertEqual(self.checkpoint(), before)
        self.assertEqual(inventory.summary(self.path)["projects"], 1)

    def test_malformed_response_redirect_cycle_and_cap(self):
        repeated = self.page(self.sample[0], cursor="again")
        for pages in [
            (httpx.Response(302, headers={"Location": "https://other.invalid/"}),),
            (httpx.ReadTimeout("timeout"),), (self.page({"server": {}}),),
            ({"servers": []},), (repeated, repeated),
            ({"servers": [], "metadata": {"count": 4}},),
        ]:
            with self.subTest(pages=pages):
                self.assertEqual(self.sync(*pages)["status"], "failed")
        with patch.object(inventory, "MAX_BYTES", 10):
            self.assertIn("byte limit", self.sync(self.page())["reason"])
        self.assertEqual(self.checkpoint(), [])
        self.assertEqual(inventory.summary(self.path)["listings"], 0)

    def test_identity_across_git_forms_and_monorepo_paths(self):
        normalize = inventory.normalize_repo
        expected = ("https://github.com/example/notes", None)
        for url in ["git+https://GitHub.com/Example/NOTES.git/?a=1#id",
                    "git@github.com:EXAMPLE/notes.git", "ssh://git@github.com/example/notes"]:
            self.assertEqual(normalize(url), expected)
        self.assertEqual(normalize("https://gitlab.com/Group/Sub/Repo.git/-/tree/main/src/Foo"),
                         ("https://gitlab.com/group/sub/repo", "src/Foo"))
        for url in ["https://github.com.invalid/a/b", "https://github.com/a/b/issues/1",
                    "https://github.com/owner", "https://github.com/owner/r/tree/main/../a",
                    "https://github.com/owner/r/tree/main/src%00bad"]:
            self.assertEqual(normalize(url), (None, None))
        a, b = self.sample[6:8]
        copy = deepcopy(a)
        copy["server"]["name"] = "alias"
        copy["server"]["repository"] = {
            "url": "https://github.com/ModelContextProtocol/Servers.git", "subfolder": "src/filesystem"
        }
        self.sync(self.page(a, b, copy))
        project = inventory.show(self.path, "alias")
        self.assertEqual(project["monorepo_path"], "src/filesystem")
        self.assertEqual(len(project["listings"]), 2)
        self.assertNotEqual(project["project_id"], inventory.show(self.path, "demo.example/git")["project_id"])
        self.assertEqual(inventory.summary(self.path)["projects"], 2)

    def test_offline_classification_no_probes_or_catalog_changes(self):
        self.path.parent.mkdir()
        catalogs = [Path(".chainpulse", name + ".duckdb")
                    for name in ("npm", "pypi", "kev", "epss", "history", "demo", "live", "inventory")]
        for path in catalogs:
            path.write_bytes(b"preserve")
        with patch("httpx.Client", side_effect=AssertionError("unexpected network")):
            self.assertEqual(inventory.refresh_official(offline=True)["items_inserted"], 9)
            self.assertEqual(inventory.refresh_official(offline=True)["items_unchanged"], 9)
        self.assertTrue(all(path.read_bytes() == b"preserve" for path in catalogs))
        demo = inventory.store_path(True)
        self.assertEqual(inventory.summary(demo)["lifecycle"], {"active": 7, "deprecated": 1, "deleted": 1})
        for name in ["hosted", "bundle", "image", "cli", "retired"]:
            project = inventory.show(demo, "demo.example/" + name)
            self.assertEqual(project["coverage_status"], "unchecked")
            self.assertEqual(project["project_type"] == "hosted_service", name == "hosted")
        self.assertEqual(inventory.show(demo, "demo.example/notes")["coverage_status"], "pending_manifest")

    def test_only_fixed_registry_endpoint_is_contacted(self):
        self.assertEqual(self.sync(self.page(*self.sample))["items_checked"], 9)
        self.assertEqual(len(self.calls), 1)
