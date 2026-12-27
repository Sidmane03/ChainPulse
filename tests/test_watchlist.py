import json
import tempfile
import unittest
from contextlib import chdir, redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import duckdb
import httpx

from chainpulse import catalog, watchlist
from chainpulse.__main__ import main


class WatchlistTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.cwd = Path(temp.name)

    def invoke(self, *args, code=0):
        out, err = StringIO(), StringIO()
        with chdir(self.cwd), redirect_stdout(out), redirect_stderr(err):
            rc = main(list(args))
        self.assertEqual(rc, code, out.getvalue() + err.getvalue())
        return out.getvalue() + err.getvalue()

    def test_offline_demo_isolation_filters_and_ranking(self):
        with patch("httpx.Client", side_effect=AssertionError("unexpected network")):
            self.assertIn("No watchlist", self.invoke("watchlist-status", code=1))
            out = self.invoke("watchlist-refresh", "--offline")
            self.assertIn("packages=6 findings=5", out)
            self.assertEqual([p.name for p in (self.cwd / ".chainpulse").iterdir()],
                             ["watchlist-demo.duckdb"])

            status = json.loads(self.invoke("watchlist-status", "--demo", "--json"))
            self.assertEqual(status["policy"], "triage-v1")
            self.assertEqual(status["scope"], "package_advisory")
            self.assertEqual(status["counts"]["by_priority"]["Malicious"], 1)
            self.assertEqual(status["counts"]["by_priority"]["Known exploited"], 1)

            # Default sort puts Malicious -> Known exploited -> High -> Medium -> Low.
            findings = json.loads(self.invoke("watchlist-findings", "--demo", "--json"))
            self.assertEqual(
                [f["priority"] for f in findings],
                ["Malicious", "Known exploited", "High", "Medium", "Low"],
            )
            # Demo mode never exposes external advisory URLs.
            self.assertTrue(all(f["source_url"] is None for f in findings))

            # Category filter, ecosystem filter, since date filter, and sort orders.
            agent = json.loads(self.invoke("watchlist-findings", "--demo", "--category", "agent", "--json"))
            self.assertEqual({f["package"] for f in agent}, {"demo-http-client", "demo-agent-kit"})
            recent = json.loads(self.invoke("watchlist-findings", "--demo", "--since", "2026-12-15",
                                            "--sort", "recent", "--json"))
            self.assertEqual([f["group_id"] for f in recent], ["MAL-2026-9001", "GHSA-demo-9001"])
            popular = json.loads(self.invoke("watchlist-packages", "--demo", "--json"))
            self.assertEqual(popular[0]["package"], "demo-zod-like")
            self.assertEqual(popular[0]["dependent_count"], 5)

            self.assertIn("Invalid --since", self.invoke("watchlist-findings", "--demo", "--since", "bad", code=1))

    def test_live_discovery_parses_npm_pypi_downloads_and_skips_extras(self):
        anchors = {
            ("npm", "@test/mcp-sdk"): ("mcp",),
            ("npm", "test-agent"): ("agent",),
            ("PyPI", "Test_MCP"): ("mcp",),
        }

        def handler(request):
            url = str(request.url)
            if url == "https://registry.npmjs.org/%40test%2Fmcp-sdk/latest":
                return httpx.Response(200, json={"version": "1.2.0", "dependencies": {"shared-lib": "^1.0.0"}})
            if url == "https://registry.npmjs.org/test-agent/latest":
                return httpx.Response(200, json={"version": "2.0.0", "peerDependencies": {"shared-lib": ">=1.0.0"}})
            if url == "https://pypi.org/pypi/test-mcp/json":
                return httpx.Response(200, json={
                    "info": {
                        "version": "0.5.0",
                        "requires_dist": [
                            "AnyIO>=4.0",
                            'pytest>=8.0; extra == "dev"',
                            "httpx>=0.27; python_version >= '3.12'",
                        ],
                    },
                    "releases": {"0.5.0": [{"upload_time_iso_8601": "2026-12-20T00:00:00Z"}]},
                })
            if url.startswith("https://api.npmjs.org/downloads/point/last-month/"):
                if "%40test%2Fmcp-sdk" in url:
                    return httpx.Response(200, json={"downloads": 12000})
                return httpx.Response(200, json={
                    "shared-lib": {"downloads": 500000},
                    "test-agent": {"downloads": 8000},
                })
            return httpx.Response(404)

        inv_path = self.cwd / "inventory.duckdb"
        with duckdb.connect(str(inv_path)) as db:
            db.execute("CREATE TABLE project_listings (packages_json VARCHAR)")
            db.execute("INSERT INTO project_listings VALUES (?)", [json.dumps([
                {"registryType": "npm", "identifier": "inv-popular"},
            ])])
            db.execute("INSERT INTO project_listings VALUES (?)", [json.dumps([
                {"registryType": "npm", "identifier": "inv-popular"},
                {"registryType": "npm", "identifier": "@test/mcp-sdk"},
            ])])

        with (patch.object(watchlist, "ANCHORS", anchors),
              patch.object(watchlist, "_match_catalog", return_value=({"collected": None, "checked": None, "warnings": []}, []))):
            target = self.cwd / "watchlist.duckdb"
            meta = watchlist.refresh(
                offline=False,
                fetch_downloads=True,
                include_inventory=True,
                transport=httpx.MockTransport(handler),
                path=target,
                inventory_path=inv_path,
            )

        pkgs = {(p["ecosystem"], p["package"]): p for p in watchlist.list_packages(target, limit=50)}
        self.assertIn(("npm", "shared-lib"), pkgs)
        shared = pkgs[("npm", "shared-lib")]
        self.assertEqual(shared["role"], "shared_dependency")
        self.assertEqual(shared["dependent_count"], 2)
        self.assertEqual(shared["categories"], ["agent", "mcp", "runtime"])
        self.assertEqual(shared["monthly_downloads"], 500000)

        self.assertIn(("PyPI", "anyio"), pkgs)
        self.assertIn(("PyPI", "httpx"), pkgs)
        self.assertNotIn(("PyPI", "pytest"), pkgs)  # optional extra skipped

        self.assertEqual(pkgs[("npm", "@test/mcp-sdk")]["inventory_listings"], 1)
        self.assertEqual(pkgs[("npm", "inv-popular")]["role"], "inventory_seed")
        self.assertEqual(pkgs[("npm", "inv-popular")]["inventory_listings"], 2)
        self.assertEqual(meta["counts"]["packages"], 7)

    def test_failed_refresh_preserves_prior_database(self):
        target = self.cwd / "watchlist.duckdb"
        watchlist.refresh(offline=True, path=target)
        before = watchlist.summary(target)
        with patch.object(watchlist, "_discover_live", side_effect=OSError("network down")):
            with self.assertRaises(OSError):
                watchlist.refresh(offline=False, path=target)
        after = watchlist.summary(target)
        self.assertEqual(before, after)
        self.assertTrue(target.with_suffix(".pending").exists())

    def test_parse_pypi_requires_ignores_invalid_and_extras(self):
        deps = watchlist._parse_pypi_requires([
            "Pydantic.Core>=2.0",
            "bad requirement === !!!",
            'ruff; extra == "lint"',
            "uvicorn>=0.30",
        ])
        self.assertEqual(deps, {"pydantic-core", "uvicorn"})

    def test_matches_local_catalog_and_separates_dates(self):
        cat_path = self.cwd / "npm.duckdb"
        record = {
            "id": "GHSA-test-1111",
            "aliases": ["CVE-2026-1111"],
            "summary": "Test advisory",
            "published": "2026-12-01T00:00:00Z",
            "modified": "2026-12-02T00:00:00Z",
            "affected": [{"package": {"ecosystem": "npm", "name": "shared-lib"},
                          "ranges": [{"type": "SEMVER", "events": [{"introduced": "0"}, {"fixed": "1.2.3"}]}]}],
        }
        with duckdb.connect(str(cat_path)) as db:
            catalog.write_metadata(db, {"source": "test", "collected": "2026-12-27T00:00:00Z",
                                        "checked": "2026-12-27T00:00:00Z", "ecosystem": "npm",
                                        "active": 1, "withdrawn": 0})
            db.execute("CREATE TABLE records (id VARCHAR, body VARCHAR)")
            db.execute("CREATE TABLE packages (name VARCHAR, id VARCHAR)")
            db.execute("CREATE TABLE groups_map (id VARCHAR, canonical VARCHAR)")
            db.execute("INSERT INTO records VALUES (?, ?)", [record["id"], json.dumps(record)])
            db.execute("INSERT INTO packages VALUES (?, ?)", ["shared-lib", record["id"]])

        pkgs = [{
            "ecosystem": "npm", "package": "shared-lib", "role": "shared_dependency",
            "categories": ["mcp", "runtime"], "dependent_count": 3, "dependents": ["a", "b", "c"],
            "inventory_listings": 0, "monthly_downloads": 1000, "latest_version": None,
            "source_url": "https://www.npmjs.com/package/shared-lib", "source_updated_at": None,
            "collected_at": "2026-12-27T01:00:00Z",
        }]
        with patch.dict(catalog.CATALOGS, {"npm": cat_path}):
            findings, _, _, observed_at = watchlist._build_findings(
                pkgs, [], demo=False, lookup=lambda f, c, demo=False: (
                    {"date": "2026-12-27T00:00:00Z", "collected": "2026-12-27T00:00:00Z",
                     "source": "test", "warnings": []},
                    {"CVE-2026-1111": 0.25} if f == "epss" else {},
                ),
            )
        self.assertEqual(len(findings), 1)
        hit = findings[0]
        self.assertEqual(hit["priority"], "High")
        self.assertEqual(hit["published_at"], "2026-12-01T00:00:00Z")
        self.assertEqual(hit["modified_at"], "2026-12-02T00:00:00Z")
        self.assertEqual(hit["observed_at"], observed_at)
        self.assertEqual(hit["source_url"], "https://osv.dev/vulnerability/GHSA-test-1111")
        self.assertEqual(hit["affected_ranges"], ["introduced 0, fixed 1.2.3"])
