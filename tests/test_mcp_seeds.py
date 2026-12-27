import json
import os
import tempfile
import unittest
import zipfile
from contextlib import chdir, redirect_stderr, redirect_stdout
from io import BytesIO, StringIO
from pathlib import Path
from unittest.mock import patch

import httpx

from chainpulse import inventory, mcp_seeds
from chainpulse.__main__ import main
from examples import inventory_demo


def docker_zip(content):
    stream = BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("mcp-registry-main/servers/notes/server.yaml", content)
        archive.writestr("mcp-registry-main/servers/other/test.yaml", "not a server")
        archive.writestr("../outside", "ignore")
    return stream.getvalue()


class SeedTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(chdir(self.enterContext(tempfile.TemporaryDirectory())))
        self.path = inventory.store_path()
        self.secret = "test-credential-42"
        self.enterContext(patch.dict(os.environ, GITHUB_TOKEN=self.secret))
        self.requests = []
        self.throttle = False

    def respond(self, request):
        url = str(request.url).split("?")[0]
        self.requests.append(url)
        if url == mcp_seeds.ENDPOINTS["reference"]:
            self.assertEqual(request.headers["authorization"], f"Bearer {self.secret}")
            if self.throttle:
                return httpx.Response(429, headers={"Retry-After": "30"}, text=self.secret)
            return httpx.Response(200, json=[
                {"type": "dir", "name": "git", "url": "https://other.invalid"},
                {"type": "dir", "name": "filesystem"},
                {"type": "file", "name": "ignore.md"},
            ])
        self.assertNotIn("authorization", request.headers)
        if url == inventory.OFFICIAL:
            return httpx.Response(200, content=inventory.SAMPLE.read_bytes())
        if url == mcp_seeds.ENDPOINTS["docker"]:
            data = docker_zip("image: mcp/notes\nsource:\n  project: https://github.com/example/notes\n")
            return httpx.Response(200, content=data)
        if url == mcp_seeds.ENDPOINTS["awesome"]:
            return httpx.Response(200, text="- [notes](https://github.com/EXAMPLE/Notes)")
        if url == mcp_seeds.ENDPOINTS["npm"]:
            self.assertEqual(dict(request.url.params), {"text": "mcp-server", "size": "250", "from": "0"})
            return httpx.Response(200, json={"objects": [{"package": {
                "name": "@example/notes", "version": "2.0.0", "publisher": {"username": "author"},
                "date": "2026-02-01T00:00:00Z",
                "links": {"repository": "git+https://github.com/example/notes.git"},
            }}]})
        self.fail("unexpected request")

    def test_cross_source_dedup_and_throttle_preserve_previous_rows(self):
        transport = httpx.MockTransport(self.respond)
        first = mcp_seeds.refresh(transport=transport)
        self.assertTrue(all(run["status"] == "success" for run in first), first)
        self.assertCountEqual(self.requests, [inventory.OFFICIAL, *mcp_seeds.ENDPOINTS.values()])
        saved = inventory.show(self.path, "@example/notes")
        self.assertEqual(saved["display_name"], "demo.example/notes")
        self.assertEqual(saved["classification_source"], "registry_explicit")
        self.assertEqual(saved["coverage_status"], "pending_manifest")
        self.assertEqual([r["registry_source"] for r in saved["listings"]],
                         ["awesome", "docker", "npm", "official"])
        self.assertEqual(saved["listings"][2]["packages"][0]["publisher"], "author")
        git = inventory.show(self.path, "git")
        self.assertEqual(len(git["listings"]), 2)
        self.assertNotEqual(git["project_id"], inventory.show(self.path, "filesystem")["project_id"])
        self.throttle = True
        second = mcp_seeds.refresh(transport=transport)
        self.assertEqual([r["items_unchanged"] for r in second], [9, 0, 1, 1, 1])
        data = inventory.summary(self.path)
        self.assertEqual(data["projects"], 9)
        self.assertEqual(data["listings"], 14)
        self.assertEqual(data["sources"]["reference"], 2)
        self.assertEqual(data["by_source"]["official"]["packages"]["npm"], 1)
        self.assertEqual(data["by_source"]["official"]["repo_backed"], 4)
        output = StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            self.assertEqual(main(["inventory-status"]), 0)
            self.assertEqual(main(["inventory-show", "@example/notes"]), 0)
        self.assertIn("HTTP 429", output.getvalue())
        self.assertIn("Retry-After 30s", output.getvalue())
        self.assertNotIn(self.secret, output.getvalue())
        self.assertNotIn(self.secret.encode(), self.path.read_bytes())
        self.assertNotIn(self.secret, json.dumps(data))

    def test_awesome_filters_and_monorepos(self):
        rows = mcp_seeds.parse_awesome("""
- [client](https://github.com/a/client)
## Server Implementations
- [repo](https://github.com/Org/Repo.git) [docs](https://github.com/x/docs)
- [same](https://github.com/org/repo/)
- [sub](https://gitlab.com/org/group/repo/-/tree/main/src/MCP)
- [![](https://img.invalid)](https://github.com/a/badge)
- [anchor](https://github.com/a/b#readme)
- [closed](https://github.com/a/example/issues)
- [user](https://github.com/hello)
- [list](https://github.com/topics/mcp)
- [domain](https://github.com.invalid/owner/project)
## Frameworks
- [other](https://github.com/a/other)
""")
        self.assertEqual([row["external_id"] for row in rows], [
            "github.com/org/repo", "gitlab.com/org/group/repo#src/MCP",
        ])

    def test_docker_limits_and_reference_identity(self):
        text = ("source:\n  project: 'https://github.com/modelcontextprotocol/servers'\n"
                "  dockerfile: src/git/Dockerfile\nrun:\n  command: [ignore]\n"
                "  project: https://github.com/other/org")
        row, = mcp_seeds.docker_definitions(docker_zip(text))
        reference, = mcp_seeds.parse_reference([{"type": "dir", "name": "git"}])
        self.assertEqual(row["project_id"], reference["project_id"])
        self.assertFalse(Path("outside").exists())
        with self.assertRaises(inventory.SourceError):
            mcp_seeds.docker_definitions(docker_zip("x" * 300000))
        with self.assertRaises(inventory.SourceError):
            mcp_seeds.docker_definitions(b"invalid zip")

    def test_reject_redirects_errors_and_echoed_credentials(self):
        responses = [
            httpx.Response(302, headers={"Location": "https://untrusted.invalid/"}),
            httpx.Response(403, headers={"Retry-After": self.secret}, text=self.secret),
            httpx.Response(200, json=[{"type": "dir", "name": self.secret}]),
            httpx.Response(200, json={"message": self.secret}),
        ]
        for response in responses:
            seen = []

            def respond(request, response=response, seen=seen):
                seen.append(request.url.host)
                return response

            run, = mcp_seeds.refresh(["reference"], transport=httpx.MockTransport(respond))
            self.assertEqual(seen, ["api.github.com"])
            self.assertEqual(run["status"], "failed")
            self.assertTrue(run["warnings"])
            self.assertNotIn(self.secret, str(run))
        self.assertEqual(inventory.summary(self.path)["listings"], 0)
        self.assertNotIn(self.secret.encode(), self.path.read_bytes())

    def test_unauthenticated_and_partial_first_refresh(self):
        os.environ.pop("GITHUB_TOKEN")

        def respond(request):
            self.assertNotIn("authorization", request.headers)
            if request.url.host == "api.github.com":
                return httpx.Response(429)
            return self.respond(request)

        runs = mcp_seeds.refresh(transport=httpx.MockTransport(respond))
        self.assertEqual([r["status"] for r in runs], ["success", "failed", "success", "success", "success"])
        self.assertEqual(inventory.summary(self.path)["listings"], 12)

    def test_demo_no_network_or_persistent_files(self):
        output = StringIO()
        with patch("socket.socket.connect", side_effect=AssertionError("network")), redirect_stdout(output):
            inventory_demo.main()
        self.assertFalse(self.path.parent.exists())
        for part in ("14 listings, 9 projects", "HTTP 429", "remote-only=1", "repo-backed=4",
                     "npm=2", "pypi=1", "mcpb=1", "hosted_service=1"):
            self.assertIn(part, output.getvalue())
