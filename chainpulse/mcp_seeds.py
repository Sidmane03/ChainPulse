"""Read-only secondary MCP catalogs. Links inside a catalog are data, never requests."""

import json
import os
import re
import zipfile
import zlib
from io import BytesIO

import httpx

from . import inventory

REFERENCE = "https://github.com/modelcontextprotocol/servers"
DOCKER = "https://github.com/docker/mcp-registry"
AWESOME = "https://github.com/punkpeye/awesome-mcp-servers"
ENDPOINTS = {
    "reference": "https://api.github.com/repos/modelcontextprotocol/servers/contents/src",
    "docker": "https://codeload.github.com/docker/mcp-registry/zip/refs/heads/main",
    "awesome": "https://raw.githubusercontent.com/punkpeye/awesome-mcp-servers/main/README.md",
    "npm": "https://registry.npmjs.org/-/v1/search",
}
SOURCES = ("official", *ENDPOINTS)


def parse_reference(entries):
    rows = {}
    if not isinstance(entries, list):
        raise ValueError("Expected GitHub directory listing")
    for entry in entries:
        if entry["type"] != "dir":
            continue
        name = entry["name"]
        if re.fullmatch(r"[a-zA-Z0-9_-][a-zA-Z0-9_.-]*", name):
            path = f"src/{name}"
            rows[name] = inventory.listing(
                "reference", name, f"{REFERENCE}/tree/main/{path}", repo=REFERENCE, subfolder=path
            )
    return list(rows.values())


def parse_docker(name, text):
    """Read only literal scalar fields from server.yaml. Ignore commands and templates."""
    fields = {}
    in_source = False
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not line[0].isspace():
            in_source = line.strip() == "source:"
        match = re.fullmatch(r"""(image|  project|  dockerfile):\s*["']?([^\s"'{}#]+)["']?\s*""", line)
        if match and (match[1] == "image" or in_source):
            fields[match[1].strip()] = match[2]
    repo = fields.get("project")
    path = None
    if inventory.normalize_repo(repo)[0] == REFERENCE:
        match = re.fullmatch(r"(src/[\w.-]+)/Dockerfile", fields.get("dockerfile", ""))
        if match:
            path = match[1]
    packages = []
    if "image" in fields:
        packages.append({"registryType": "oci", "identifier": fields["image"]})
    return inventory.listing(
        "docker", name, f"{DOCKER}/blob/main/servers/{name}/server.yaml",
        repo=repo, subfolder=path, packages=packages,
    )


def docker_definitions(body):
    """One bounded archive avoids one request per server. Never extract files to disk."""
    rows = {}
    total = 0
    try:
        with zipfile.ZipFile(BytesIO(body)) as archive:
            for entry in archive.infolist():
                match = re.fullmatch(r"mcp-registry-main/servers/([\w.-]+)/server\.ya?ml", entry.filename)
                if not match or match[1] in (".", ".."):
                    continue
                total += entry.file_size
                if entry.file_size > 256 * 1024 or total > inventory.MAX_BYTES:
                    raise inventory.SourceError("Docker definitions exceed byte limit")
                text = archive.read(entry).decode("utf-8")
                rows[match[1]] = parse_docker(match[1], text)
    except (zipfile.BadZipFile, RuntimeError, zlib.error, EOFError) as exc:
        raise inventory.SourceError("Invalid Docker catalog archive") from exc
    return list(rows.values())


def parse_awesome(markdown):
    """Only the leading repository link of a server bullet, excluding badges and prose."""
    section = re.split(r"(?im)^## Server Implementations\s*$", markdown, maxsplit=1)[-1]
    section = re.split(r"(?m)^## ", section, maxsplit=1)[0]
    rows = {}
    for line in section.splitlines():
        match = re.match(r"\s*[-*+]\s+\[[^\[\]]+\]\((https?://[^\s)#]+)\)", line, re.I)
        if not match:
            continue
        repo, path = inventory.normalize_repo(match[1])
        if repo and repo != AWESOME:
            name = repo.removeprefix("https://") + (f"#{path}" if path else "")
            rows[name] = inventory.listing("awesome", name, AWESOME, repo=repo, subfolder=path)
    return list(rows.values())


def parse_npm(data):
    rows = {}
    if not isinstance(data["objects"], list):
        raise ValueError("Expected npm search results")
    for obj in data["objects"]:
        package = obj["package"]
        name = package["name"]
        version = package["version"]
        links = package.get("links", {})
        if not isinstance(links, dict) or not isinstance(version, str):
            raise ValueError("Invalid npm package")
        info = {"registryType": "npm", "identifier": name, "version": version}
        publisher = package.get("publisher")
        if isinstance(publisher, dict) and isinstance(publisher.get("username"), str):
            info["publisher"] = publisher["username"]
        rows[name] = inventory.listing(
            "npm", name, links.get("npm") or f"https://www.npmjs.com/package/{name}",
            repo=links.get("repository") or None, packages=[info], version=version,
            status="deprecated" if package.get("deprecated") else "active",
            published=package.get("date"),
        )
    return list(rows.values())


def _fetch(source, transport):
    # Only the fixed GitHub REST endpoint receives the optional credential.
    url = ENDPOINTS[source]
    headers = {}
    params = None
    token = None
    if source == "reference":
        token = os.getenv("GITHUB_TOKEN")
        if token:
            headers["Authorization"] = f"Bearer {token}"
    if source == "npm":
        params = {"text": "mcp-server", "size": 250, "from": 0}
    with httpx.Client(timeout=20, transport=transport, follow_redirects=False) as client:
        body = inventory.download(client, url, params=params, headers=headers)
    if source == "reference":
        rows = parse_reference(json.loads(body))
        if token and any(token in row["external_id"] for row in rows):
            raise inventory.SourceError("Unexpected credential in response")
        return rows
    if source == "docker":
        return docker_definitions(body)
    if source == "awesome":
        return parse_awesome(body.decode("utf-8"))
    return parse_npm(json.loads(body))


def _sample(source):
    """Synthetic overlap with the bundled Official Registry sample."""
    if source == "reference":
        return parse_reference([{"type": "dir", "name": n} for n in ("filesystem", "git")])
    if source == "docker":
        return [parse_docker(
            "notes", "image: mcp/demo-notes\nsource:\n  project: https://github.com/example/notes"
        )]
    if source == "awesome":
        return parse_awesome("- [Notes](https://github.com/example/notes.git)")
    return parse_npm({"objects": [{"package": {
        "name": "@example/notes", "version": "1.0.0", "date": "2026-01-01T00:00:00Z",
        "links": {"repository": "git+https://github.com/example/notes.git"},
    }}]})


def refresh(sources=None, *, offline=False, max_pages=None, transport=None, progress=None):
    """Isolate failures by source. A failed fetch never replaces earlier observations."""
    results = []
    for source in dict.fromkeys(sources or SOURCES):
        if source == "official":
            results.append(inventory.refresh_official(
                offline=offline, max_pages=max_pages, transport=transport, progress=progress
            ))
            continue
        if source not in ENDPOINTS:
            raise ValueError("Unknown inventory source")

        def fetch(_, source=source):
            rows = _sample(source) if offline else _fetch(source, transport)
            if not rows:
                raise inventory.SourceError("No usable server listings in catalog")
            return rows, True

        results.append(inventory.collect(inventory.store_path(offline), source, fetch))
    return results
