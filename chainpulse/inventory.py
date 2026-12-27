"""Local MCP inventory. Only explicit refreshes contact fixed public sources."""

import hashlib
import json
import re
import time
from collections import Counter
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit
from uuid import NAMESPACE_URL, uuid5

import duckdb
import httpx

from .live import SourceError, bounded_chunks
from .store import now

OFFICIAL = "https://registry.modelcontextprotocol.io/v0.1/servers"
OFFICIAL_META = "io.modelcontextprotocol.registry/official"
SAMPLE = Path(__file__).with_name("data") / "mcp_inventory_sample.json"
MAX_BYTES = 8 * 1024 * 1024
SCHEMA = """
CREATE TABLE IF NOT EXISTS projects (
    project_id VARCHAR PRIMARY KEY, project_type VARCHAR, classification_source VARCHAR,
    canonical_repo_url VARCHAR, monorepo_path VARCHAR, display_name VARCHAR,
    coverage_status VARCHAR, first_seen_at VARCHAR, last_checked_at VARCHAR
);
CREATE TABLE IF NOT EXISTS project_listings (
    listing_id VARCHAR PRIMARY KEY, project_id VARCHAR NOT NULL REFERENCES projects(project_id),
    registry_source VARCHAR, external_id VARCHAR, listing_url VARCHAR, version VARCHAR,
    lifecycle_status VARCHAR, source_published_at VARCHAR, source_updated_at VARCHAR,
    status_changed_at VARCHAR, is_latest BOOLEAN, packages_json VARCHAR, remotes_json VARCHAR,
    coverage_status VARCHAR, raw_hash VARCHAR, collected_at VARCHAR,
    UNIQUE (registry_source, external_id)
);
CREATE TABLE IF NOT EXISTS sync_checkpoints (
    source_name VARCHAR PRIMARY KEY, cursor VARCHAR, updated_since VARCHAR,
    etag VARCHAR, last_success_at VARCHAR
);
CREATE SEQUENCE IF NOT EXISTS collector_id;
CREATE TABLE IF NOT EXISTS collector_runs (
    id BIGINT PRIMARY KEY DEFAULT nextval('collector_id'), source_name VARCHAR,
    started_at VARCHAR, finished_at VARCHAR, status VARCHAR,
    items_checked INTEGER DEFAULT 0, items_inserted INTEGER DEFAULT 0,
    items_updated INTEGER DEFAULT 0, items_unchanged INTEGER DEFAULT 0,
    warnings_json VARCHAR DEFAULT '[]', reason VARCHAR
);
"""


def store_path(demo=False):
    return Path(".chainpulse") / ("inventory-demo.duckdb" if demo else "inventory.duckdb")


def _repository_url(url):
    if not isinstance(url, str) or not url:
        return None
    url = re.sub(r"^git@(github\.com|gitlab\.com):", r"https://\1/", url.strip(), flags=re.I)
    try:
        parsed = urlsplit(url.removeprefix("git+"))
        host = parsed.hostname
        if (host not in ("github.com", "gitlab.com") or parsed.port is not None
                or parsed.scheme not in ("http", "https", "ssh", "git")
                or parsed.username not in (None, "git") or parsed.password is not None):
            return None
    except ValueError:
        return None
    return parsed


def normalize_repo(url, subfolder=None):
    """Return a canonical URL and case-sensitive subpath, or no usable repository."""
    parsed = _repository_url(url)
    if not parsed:
        return None, None
    host = parsed.hostname
    pieces = unquote(parsed.path).strip("/").split("/")
    if host == "github.com":
        repo, tail = pieces[:2], pieces[2:]
        if repo[0].lower() in {"orgs", "topics", "users", "collections", "marketplace", "sponsors"}:
            return None, None
    elif "-" in pieces[2:]:
        split = pieces.index("-", 2)
        repo, tail = pieces[:split], pieces[split + 1:]
    elif "tree" in pieces[2:]:
        split = pieces.index("tree", 2)
        repo, tail = pieces[:split], pieces[split:]
    else:
        repo, tail = pieces, []
    if tail and (len(tail) < 2 or tail[0] != "tree" or not tail[1]):
        return None, None
    subfolder = subfolder or "/".join(tail[2:])
    repo[-1] = repo[-1].lower().removesuffix(".git")
    if len(repo) < 2 or any(
        not re.fullmatch(r"[A-Za-z0-9_.-]+", p) or p in (".", "..") for p in repo
    ):
        return None, None
    if subfolder:
        subfolder = subfolder.strip("/").removeprefix("./")
        if not subfolder.isprintable() or any(p in ("", ".", "..") or "\\" in p for p in subfolder.split("/")):
            return None, None
    return f"https://{host}/{'/'.join(repo).lower()}", subfolder or None


def _json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _text(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Missing or invalid inventory field")
    value.encode("utf-8")
    return value


def _date(value):
    stamp = datetime.fromisoformat(_text(value))
    if not stamp.tzinfo:
        raise ValueError("Source timestamp needs a time zone")
    return stamp.astimezone(UTC)


def _listing_types(packages, remotes):
    if not isinstance(packages, list) or not isinstance(remotes, list):
        raise ValueError("Invalid listing collections")
    types = set()
    for package in packages:
        types.add(_text(package["registryType"]))
        _text(package["identifier"])
    for remote in remotes:
        _text(remote["url"])
    return types


def listing(source, name, url, *, repo=None, subfolder=None, version=None, status="active",
            published=None, updated=None, status_changed=None, is_latest=None, packages=None,
            remotes=None, raw=None):
    """Use source IDs for observations and repository/package identity for projects."""
    _text(name)
    if version is not None:
        _text(version)
    for stamp in (published, updated, status_changed):
        if stamp is not None:
            _date(stamp)
    if status not in ("active", "deprecated", "deleted"):
        raise ValueError("Invalid listing lifecycle")
    if is_latest is not None and not isinstance(is_latest, bool):
        raise ValueError("Invalid isLatest flag")
    if repo is not None:
        _text(repo)
    if subfolder is not None and not isinstance(subfolder, str):
        raise ValueError("Invalid repository subfolder")
    canonical, path = normalize_repo(repo, subfolder)
    packages = [] if packages is None else packages
    remotes = [] if remotes is None else remotes
    types = _listing_types(packages, remotes)

    identity = f"registry:{source}:{name}"
    if canonical:
        identity = f"repo:{canonical}" + (f"#{path}" if path else "")
    elif packages:
        first = packages[0]
        identity = f"pkg:{first['registryType']}:{first['identifier']}"
    hosted = remotes and not repo and not packages
    pending = not types.isdisjoint({"npm", "pypi"}) or (canonical is not None and not types)
    row = dict(
        listing_id=str(uuid5(NAMESPACE_URL, f"listing:{source}:{name}")),
        project_id=str(uuid5(NAMESPACE_URL, identity)),
        project_type="hosted_service" if hosted else "mcp_server",
        canonical_repo_url=canonical, monorepo_path=path,
        coverage_status="pending_manifest" if pending else "unchecked",
        registry_source=source, external_id=name, listing_url=_text(url), version=version,
        lifecycle_status=status, source_published_at=published, source_updated_at=updated,
        status_changed_at=status_changed, is_latest=is_latest, packages_json=_json(packages),
        remotes_json=_json(remotes),
    )
    row["raw_hash"] = hashlib.sha256(_json(raw if raw is not None else row).encode()).hexdigest()
    return row


def parse_server(entry):
    server = entry["server"]
    meta = entry["_meta"][OFFICIAL_META]
    name = _text(server["name"])
    repository = server.get("repository", {})
    if not isinstance(repository, dict):
        raise ValueError("Invalid repository")
    return listing(
        "official", name, f"{OFFICIAL}/{quote(name, safe='')}/versions/latest",
        version=_text(server["version"]), repo=repository.get("url"),
        subfolder=repository.get("subfolder"), packages=server.get("packages", []),
        remotes=server.get("remotes", []), status=meta["status"],
        published=_text(meta["publishedAt"]), updated=_text(meta["updatedAt"]),
        status_changed=meta.get("statusChangedAt"), is_latest=meta.get("isLatest"), raw=entry,
    )


def download(client, url, *, params=None, headers=None):
    """Callers supply fixed endpoints. Never follow a link from the returned metadata."""
    with client.stream("GET", url, params=params, headers=headers, follow_redirects=False) as r:
        if r.status_code != 200:
            delay = r.headers.get("Retry-After", "")
            message = f"HTTP {r.status_code}"
            if r.status_code in (403, 429) or delay:
                message += " (access limited or throttled)"
            if re.fullmatch(r"[0-9]{1,10}", delay):
                message += f" | Retry-After {delay}s"
            raise SourceError(message)
        return b"".join(bounded_chunks(r, MAX_BYTES, "Source response exceeds byte limit"))


def _registry_page(page):
    metadata, servers = page["metadata"], page["servers"]
    if not isinstance(servers, list) or not isinstance(metadata, dict):
        raise SourceError("Invalid registry page")
    if metadata.get("count", len(servers)) != len(servers):
        raise SourceError("Invalid registry page count")
    return servers, metadata.get("nextCursor")


def _pages(client, since, max_pages, progress):
    params = {"version": "latest", "limit": 100}
    if since:
        overlap = _date(since) - timedelta(seconds=60)
        params["updated_since"] = overlap.isoformat().replace("+00:00", "Z")
    cursors = set()
    rows = {}
    while True:
        page = json.loads(download(client, OFFICIAL, params=params))
        servers, cursor = _registry_page(page)
        for entry in servers:
            row = parse_server(entry)
            key = row["external_id"]
            if key not in rows or _date(row["source_updated_at"]) >= _date(rows[key]["source_updated_at"]):
                rows[key] = row
        if progress:
            progress(len(cursors) + 1, len(rows))
        if cursor is None or cursor == "":
            return list(rows.values()), True
        if _text(cursor) in cursors:
            raise SourceError("Registry repeated a cursor")
        cursors.add(cursor)
        if max_pages is not None and len(cursors) >= max_pages:
            return list(rows.values()), False
        params["cursor"] = cursor
        time.sleep(0.15)


def refresh_official(*, offline=False, max_pages=None, transport=None, progress=None):
    if max_pages is not None and max_pages < 1:
        raise ValueError("max_pages must be positive")

    def fetch(since):
        if offline:
            servers, _ = _registry_page(json.loads(SAMPLE.read_bytes()))
            return [parse_server(entry) for entry in servers], True
        with httpx.Client(timeout=20, follow_redirects=False, transport=transport) as client:
            return _pages(client, since, max_pages, progress)

    return collect(store_path(offline), "official", fetch)


def upsert_listings(db, rows, stamp):
    """Publish a validated batch inside the caller's transaction, including shared repos."""
    if not rows:
        return 0, 0
    db.execute("CREATE TEMP TABLE staged AS SELECT s.* FROM unnest(?) AS batch(s)", [rows])
    if rows[0]["registry_source"] == "official":
        # Ignore an older replay before it can change the repository or lifecycle.
        db.execute("""
            DELETE FROM staged s USING project_listings p
            WHERE p.listing_id = s.listing_id
              AND s.source_updated_at::TIMESTAMPTZ < p.source_updated_at::TIMESTAMPTZ
        """)
    db.execute("""
        INSERT INTO projects
        SELECT project_id, project_type,
               IF(registry_source='official', 'registry_explicit', 'curated_seed'),
               canonical_repo_url, monorepo_path, external_id, coverage_status, ?, ?
        FROM staged
        QUALIFY row_number() OVER (PARTITION BY project_id ORDER BY external_id) = 1
        ON CONFLICT (project_id) DO UPDATE SET
            last_checked_at=excluded.last_checked_at, project_type=excluded.project_type
    """, [stamp, stamp])
    result = db.execute("""
        MERGE INTO project_listings AS p
        USING (SELECT * EXCLUDE (canonical_repo_url, monorepo_path, project_type),
                      ? AS collected_at FROM staged) AS s
        ON p.listing_id = s.listing_id
        WHEN MATCHED AND (p.raw_hash != s.raw_hash OR p.project_id != s.project_id)
            THEN UPDATE BY NAME
        WHEN NOT MATCHED THEN INSERT BY NAME
        RETURNING merge_action
    """, [stamp])
    actions = Counter(action for action, in result.fetchall())
    # Choose a label deterministically even if the sources arrive in a different order.
    db.execute("""
        UPDATE projects AS p SET
            display_name = l.label,
            classification_source = IF(l.official, 'registry_explicit', 'curated_seed'),
            coverage_status = IF(l.pending, 'pending_manifest', 'unchecked')
        FROM (
            SELECT project_id, bool_or(registry_source='official') AS official,
                   first(external_id ORDER BY registry_source!='official', external_id) AS label,
                   bool_or(coverage_status='pending_manifest') AS pending
            FROM project_listings GROUP BY project_id
        ) l WHERE l.project_id = p.project_id
            AND (p.display_name != l.label OR (p.coverage_status='pending_manifest') != l.pending
                 OR (p.classification_source='registry_explicit') != l.official)
    """)
    return actions["INSERT"], actions["UPDATE"]


def _records(result):
    names = [col[0] for col in result.description]
    return [dict(zip(names, row, strict=True)) for row in result.fetchall()]


def _run(row):
    row["warnings"] = json.loads(row.pop("warnings_json"))
    return row


def collect(path, source, fetch):
    """Record the attempt, release DuckDB during I/O, then commit rows and watermark together."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(path)) as db:
        db.execute(SCHEMA)
        db.execute("""
            UPDATE collector_runs SET status='interrupted', finished_at=?,
                reason='Collector stopped or superseded before publication'
            WHERE source_name=? AND status='running'
        """, [now(), source])
        checkpoint = db.execute(
            "SELECT updated_since FROM sync_checkpoints WHERE source_name=?", [source]
        ).fetchone()
        since = checkpoint[0] if checkpoint else None
        started = now()
        run_id, = db.execute("""
            INSERT INTO collector_runs(source_name, started_at, status)
            VALUES (?, ?, 'running') RETURNING id
        """, [source, started]).fetchone()

    try:
        rows, complete = fetch(since)
        if source == "official" and rows:
            # Early pages can change while later ones are loading. The next sync
            # must cover the entire traversal, even if it took more than a minute.
            newest = max((row["source_updated_at"] for row in rows), key=_date)
            watermark = min(started, newest, key=_date)
            since = max(since, watermark, key=_date) if since else watermark
        with duckdb.connect(str(path)) as db:
            db.begin()
            # A competing refresh may have superseded this run while the file was closed.
            active = db.execute(
                "SELECT id FROM collector_runs WHERE id=? AND status='running'", [run_id]
            ).fetchone()
            if active:
                stamp = now()
                inserted, updated = upsert_listings(db, rows, stamp)
                warnings = []
                if complete:
                    db.execute("""
                        INSERT OR REPLACE INTO sync_checkpoints
                        VALUES (?, NULL, ?, NULL, ?)
                    """, [source, since, stamp])
                else:
                    warnings.append("Reached --max-pages. Partial inventory, checkpoint unchanged.")
                db.execute("""
                    UPDATE collector_runs SET finished_at=?, status=?, items_checked=?,
                        items_inserted=?, items_updated=?, items_unchanged=?, warnings_json=?
                    WHERE id=?
                """, [stamp, "success" if complete else "truncated", len(rows), inserted,
                      updated, len(rows) - inserted - updated, _json(warnings), run_id])
            db.commit()
    except (httpx.HTTPError, ValueError, KeyError, TypeError, OSError, OverflowError,
            RecursionError, duckdb.Error, KeyboardInterrupt) as exc:
        reason = str(exc) if isinstance(exc, SourceError) else type(exc).__name__
        interrupted = isinstance(exc, KeyboardInterrupt)
        with duckdb.connect(str(path)) as db:
            db.execute("""
                UPDATE collector_runs SET finished_at=?, status=?, reason=?, warnings_json=?
                WHERE id=? AND status='running'
            """, [now(), "interrupted" if interrupted else "failed", reason, _json([reason]), run_id])
        if interrupted:
            raise
    with duckdb.connect(str(path), read_only=True) as db:
        return _run(_records(db.execute("SELECT * FROM collector_runs WHERE id=?", [run_id]))[0])


def summary(path):
    """Count projects once and report package types per source listing."""
    with duckdb.connect(str(path), read_only=True) as db:
        projects = _records(db.execute("""
            SELECT project_type, canonical_repo_url, coverage_status FROM projects
            SEMI JOIN project_listings USING (project_id)
        """))
        listings = db.execute("""
            SELECT registry_source, lifecycle_status, packages_json, project_type,
                   canonical_repo_url IS NOT NULL
            FROM project_listings JOIN projects USING (project_id)
        """).fetchall()
        runs = _records(db.execute("""
            SELECT * FROM collector_runs
            QUALIFY row_number() OVER (PARTITION BY source_name ORDER BY id DESC) = 1
            ORDER BY source_name
        """))
        checkpoints = _records(db.execute("SELECT * FROM sync_checkpoints ORDER BY source_name"))
    types = Counter(p["project_type"] for p in projects)
    packages = Counter()
    by_source = {}
    for source, _, data, kind, repo in listings:
        group = by_source.setdefault(source, {
            "listings": 0, "remote_only": 0, "repo_backed": 0, "packages": Counter(),
        })
        group["listings"] += 1
        group["remote_only"] += kind == "hosted_service"
        group["repo_backed"] += repo
        kinds = {pkg["registryType"] for pkg in json.loads(data)}
        group["packages"].update(kinds)
        packages.update(kinds)
    return {
        "projects": len(projects), "listings": len(listings),
        "remote_only": types["hosted_service"],
        "repo_backed": sum(p["canonical_repo_url"] is not None for p in projects),
        "project_types": dict(types), "packages": dict(packages),
        "coverage": dict(Counter(p["coverage_status"] for p in projects)),
        "sources": {source: group["listings"] for source, group in by_source.items()},
        "by_source": by_source,
        "lifecycle": dict(Counter(row[1] for row in listings)),
        "runs": [_run(r) for r in runs], "checkpoints": checkpoints,
    }


def show(path, key):
    """Look up by project UUID, display name or any contributing external ID."""
    with duckdb.connect(str(path), read_only=True) as db:
        projects = _records(db.execute("""
            SELECT * FROM projects p WHERE EXISTS (
                SELECT 1 FROM project_listings l WHERE p.project_id=l.project_id
                    AND (p.project_id=? OR p.display_name=? OR l.external_id=?)
            ) ORDER BY project_id
        """, [key, key, key]))
        if not projects:
            return None
        if len(projects) > 1:
            raise ValueError("Ambiguous name, use a project ID from " +
                             ", ".join(p["project_id"] for p in projects))
        project = projects[0]
        listings = _records(db.execute("""
            SELECT * FROM project_listings WHERE project_id=? ORDER BY registry_source, external_id
        """, [project["project_id"]]))
    for row in listings:
        for field in ("packages", "remotes"):
            row[field] = json.loads(row.pop(field + "_json"))
    project["listings"] = listings
    return project
