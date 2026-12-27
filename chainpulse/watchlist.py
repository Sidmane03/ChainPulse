"""Dependency-first watchlist tracking widely used MCP and AI-agent packages."""

import json
import re
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import quote

import duckdb
import httpx
from packaging.requirements import InvalidRequirement, Requirement
from packaging.utils import canonicalize_name

from . import catalog, inventory, triage
from .live import bounded_chunks
from .store import metadata, now, staging, write_metadata

ROOT = Path(".chainpulse")
STORE = ROOT / "watchlist.duckdb"
DEMO_STORE = ROOT / "watchlist-demo.duckdb"
DEMO_FIXTURE = Path(__file__).parent / "data" / "watchlist_demo.json"
OSV_WEB = "https://osv.dev/vulnerability/"

MAX_JSON_BYTES = 4 * 1024 * 1024
TIMEOUT_SECONDS = 15.0
DOWNLOAD_CHUNK = 64
ALLOWED_HOSTS = frozenset({"registry.npmjs.org", "api.npmjs.org", "pypi.org"})
VALID_CATEGORIES = ("mcp", "agent", "runtime")
VALID_ROLES = ("anchor", "shared_dependency", "inventory_seed")
VALID_SORTS = ("priority", "recent", "popular")

# Curated anchor packages across MCP and AI-agent ecosystems.
# Runtime dependencies of these anchors are discovered automatically from live registries.
ANCHORS: dict[tuple[str, str], tuple[str, ...]] = {
    # npm — MCP
    ("npm", "@modelcontextprotocol/sdk"): ("mcp",),
    ("npm", "@modelcontextprotocol/inspector"): ("mcp",),
    ("npm", "fastmcp"): ("mcp",),
    ("npm", "mcp-remote"): ("mcp",),
    ("npm", "mcp-proxy"): ("mcp",),
    # npm — AI agents & LLM SDKs
    ("npm", "langchain"): ("agent",),
    ("npm", "@langchain/core"): ("agent",),
    ("npm", "@langchain/langgraph"): ("agent",),
    ("npm", "@mastra/core"): ("agent",),
    ("npm", "llamaindex"): ("agent",),
    ("npm", "ai"): ("agent",),
    ("npm", "openai"): ("agent",),
    ("npm", "@anthropic-ai/sdk"): ("agent",),
    ("npm", "@google/genai"): ("agent",),
    # PyPI — MCP
    ("PyPI", "mcp"): ("mcp",),
    ("PyPI", "fastmcp"): ("mcp",),
    # PyPI — AI agents & LLM SDKs
    ("PyPI", "langchain"): ("agent",),
    ("PyPI", "langchain-core"): ("agent",),
    ("PyPI", "langgraph"): ("agent",),
    ("PyPI", "crewai"): ("agent",),
    ("PyPI", "autogen-agentchat"): ("agent",),
    ("PyPI", "google-adk"): ("agent",),
    ("PyPI", "openai-agents"): ("agent",),
    ("PyPI", "pydantic-ai"): ("agent",),
    ("PyPI", "smolagents"): ("agent",),
    ("PyPI", "llama-index"): ("agent",),
    ("PyPI", "openai"): ("agent",),
    ("PyPI", "anthropic"): ("agent",),
}

SCHEMA = """
CREATE TABLE watchlist_packages (
    ecosystem VARCHAR NOT NULL,
    package VARCHAR NOT NULL,
    role VARCHAR NOT NULL,
    categories VARCHAR NOT NULL,
    dependent_count INTEGER NOT NULL,
    dependents VARCHAR NOT NULL,
    inventory_listings INTEGER NOT NULL,
    monthly_downloads BIGINT,
    latest_version VARCHAR,
    source_url VARCHAR,
    source_updated_at VARCHAR,
    collected_at VARCHAR NOT NULL,
    advisory_count INTEGER NOT NULL,
    highest_priority VARCHAR,
    PRIMARY KEY (ecosystem, package)
);
CREATE TABLE watchlist_findings (
    finding_id VARCHAR PRIMARY KEY,
    ecosystem VARCHAR NOT NULL,
    package VARCHAR NOT NULL,
    group_id VARCHAR NOT NULL,
    priority VARCHAR NOT NULL,
    priority_rank INTEGER NOT NULL,
    reason VARCHAR NOT NULL,
    cves VARCHAR NOT NULL,
    malicious VARCHAR NOT NULL,
    kev BOOLEAN,
    epss DOUBLE,
    cvss_score DOUBLE,
    cvss_version VARCHAR,
    summary VARCHAR,
    affected_ranges VARCHAR NOT NULL,
    source_ids VARCHAR NOT NULL,
    source_url VARCHAR,
    published_at VARCHAR,
    modified_at VARCHAR,
    observed_at VARCHAR NOT NULL,
    categories VARCHAR NOT NULL,
    role VARCHAR NOT NULL,
    dependent_count INTEGER NOT NULL,
    dependents VARCHAR NOT NULL,
    monthly_downloads BIGINT
);
"""

DATE_PREFIX = re.compile(r"^[0-9]{4}(-[0-9]{2}(-[0-9]{2})?)?$")


def store_path(demo=False):
    return DEMO_STORE if demo else STORE


def _norm(ecosystem, name):
    return canonicalize_name(name) if ecosystem == "PyPI" else name.strip()


def _fetch_json(client, url, warnings, label):
    parsed = httpx.URL(url)
    if parsed.scheme != "https" or parsed.host not in ALLOWED_HOSTS:
        raise ValueError("Disallowed registry host")
    try:
        with client.stream("GET", url) as response:
            if response.status_code != 200:
                warnings.append(f"{label}: HTTP {response.status_code}")
                return None
            raw = b"".join(bounded_chunks(response, MAX_JSON_BYTES, f"{label} exceeds 4 MiB"))
        return json.loads(raw)
    except (httpx.HTTPError, ValueError, RecursionError) as exc:
        warnings.append(f"{label}: {type(exc).__name__}")
        return None


def _parse_pypi_requires(requires_dist):
    """Extract core runtime dependencies, skipping optional extras."""
    deps = set()
    if not isinstance(requires_dist, list):
        return deps
    for item in requires_dist:
        if not isinstance(item, str) or not item.strip():
            continue
        try:
            req = Requirement(item)
        except InvalidRequirement:
            continue
        if req.marker and "extra" in str(req.marker):
            continue
        deps.add(canonicalize_name(req.name))
    return deps


def _collect_npm_anchor(client, pkg, warnings):
    url = f"https://registry.npmjs.org/{quote(pkg, safe='')}/latest"
    data = _fetch_json(client, url, warnings, f"npm {pkg}")
    if not isinstance(data, dict):
        return None, set(), None
    version = data.get("version") if isinstance(data.get("version"), str) else None
    deps = set()
    for field in ("dependencies", "peerDependencies"):
        section = data.get(field)
        if isinstance(section, dict):
            deps.update(name for name in section if isinstance(name, str) and name.strip())
    return version, deps, None


def _collect_pypi_anchor(client, pkg, warnings):
    url = f"https://pypi.org/pypi/{quote(pkg, safe='')}/json"
    data = _fetch_json(client, url, warnings, f"PyPI {pkg}")
    if not isinstance(data, dict):
        return None, set(), None
    info = data.get("info") if isinstance(data.get("info"), dict) else {}
    version = info.get("version") if isinstance(info.get("version"), str) else None
    deps = _parse_pypi_requires(info.get("requires_dist"))
    updated = None
    releases = data.get("releases")
    if version and isinstance(releases, dict):
        files = releases.get(version)
        if isinstance(files, list) and files and isinstance(files[0], dict):
            stamp = files[0].get("upload_time_iso_8601")
            if isinstance(stamp, str):
                updated = stamp
    return version, deps, updated


def _read_inventory_counts(inv_path, warnings):
    """Read npm/pypi package listing counts from local inventory.duckdb if present."""
    counts = defaultdict(int)
    if not inv_path.exists():
        return counts
    try:
        with duckdb.connect(str(inv_path), read_only=True) as db:
            rows = db.execute("SELECT packages_json FROM project_listings WHERE packages_json IS NOT NULL").fetchall()
        for (raw,) in rows:
            for item in json.loads(raw):
                if not isinstance(item, dict):
                    continue
                kind = str(item.get("registryType") or item.get("type") or "").lower()
                name = item.get("identifier") or item.get("name")
                if not isinstance(name, str) or not name.strip():
                    continue
                if kind == "npm":
                    counts[("npm", name.strip())] += 1
                elif kind == "pypi":
                    counts[("PyPI", canonicalize_name(name))] += 1
    except (duckdb.Error, OSError, ValueError, TypeError) as exc:
        warnings.append(f"inventory seed skipped: {type(exc).__name__}")
    return counts


def _fetch_npm_downloads(client, names, warnings):
    """Fetch last-month npm downloads (bulk for unscoped, single for scoped)."""
    downloads = {}
    scoped = [n for n in names if n.startswith("@")]
    unscoped = [n for n in names if not n.startswith("@")]
    for start in range(0, len(unscoped), DOWNLOAD_CHUNK):
        batch = unscoped[start:start + DOWNLOAD_CHUNK]
        if len(batch) == 1:
            url = f"https://api.npmjs.org/downloads/point/last-month/{quote(batch[0], safe='')}"
            data = _fetch_json(client, url, warnings, f"downloads {batch[0]}")
            if isinstance(data, dict) and isinstance(data.get("downloads"), int):
                downloads[batch[0]] = data["downloads"]
            continue
        url = "https://api.npmjs.org/downloads/point/last-month/" + ",".join(quote(n, safe="") for n in batch)
        data = _fetch_json(client, url, warnings, f"downloads batch {start // DOWNLOAD_CHUNK + 1}")
        if isinstance(data, dict):
            for pkg, entry in data.items():
                if isinstance(entry, dict) and isinstance(entry.get("downloads"), int):
                    downloads[pkg] = entry["downloads"]
    for pkg in scoped:
        url = f"https://api.npmjs.org/downloads/point/last-month/{quote(pkg, safe='')}"
        data = _fetch_json(client, url, warnings, f"downloads {pkg}")
        if isinstance(data, dict) and isinstance(data.get("downloads"), int):
            downloads[pkg] = data["downloads"]
    return downloads


def _discover_live(*, fetch_downloads=True, include_inventory=True, transport=None,
                   inventory_path=None, max_shared=150):
    warnings = []
    collected = now()
    tracked: dict[tuple[str, str], dict] = {}
    dep_to_anchors: dict[tuple[str, str], set[str]] = defaultdict(set)
    dep_to_categories: dict[tuple[str, str], set[str]] = defaultdict(set)

    with httpx.Client(timeout=TIMEOUT_SECONDS, follow_redirects=False, transport=transport) as client:
        for (eco, pkg), cats in ANCHORS.items():
            norm_pkg = _norm(eco, pkg)
            if eco == "npm":
                version, deps, updated = _collect_npm_anchor(client, norm_pkg, warnings)
                url = f"https://www.npmjs.com/package/{quote(norm_pkg, safe='/@')}"
            else:
                version, deps, updated = _collect_pypi_anchor(client, norm_pkg, warnings)
                url = f"https://pypi.org/project/{quote(norm_pkg, safe='')}/"
            tracked[(eco, norm_pkg)] = {
                "ecosystem": eco,
                "package": norm_pkg,
                "role": "anchor",
                "categories": set(cats),
                "dependents": set(),
                "inventory_listings": 0,
                "monthly_downloads": None,
                "latest_version": version,
                "source_url": url,
                "source_updated_at": updated,
                "collected_at": collected,
            }
            for dep in deps:
                dep_norm = _norm(eco, dep)
                if (eco, dep_norm) in ANCHORS:
                    dep_to_anchors[(eco, dep_norm)].add(norm_pkg)
                    dep_to_categories[(eco, dep_norm)].update(cats)
                    continue
                dep_to_anchors[(eco, dep_norm)].add(norm_pkg)
                dep_to_categories[(eco, dep_norm)].update(cats)
                dep_to_categories[(eco, dep_norm)].add("runtime")

        # Attach anchor cross-dependencies.
        for key, anchors in dep_to_anchors.items():
            if key in tracked:
                tracked[key]["dependents"].update(anchors)
                tracked[key]["categories"].update(dep_to_categories[key])

        # Select top shared dependencies (prioritize multi-anchor deps first, then alphabetical).
        shared_keys = [k for k in dep_to_anchors if k not in tracked]
        shared_keys.sort(key=lambda k: (-len(dep_to_anchors[k]), k[0], k[1]))
        for eco, pkg in shared_keys[:max_shared]:
            url = (f"https://www.npmjs.com/package/{quote(pkg, safe='/@')}" if eco == "npm"
                   else f"https://pypi.org/project/{quote(pkg, safe='')}/")
            tracked[(eco, pkg)] = {
                "ecosystem": eco,
                "package": pkg,
                "role": "shared_dependency",
                "categories": set(dep_to_categories[(eco, pkg)]),
                "dependents": set(dep_to_anchors[(eco, pkg)]),
                "inventory_listings": 0,
                "monthly_downloads": None,
                "latest_version": None,
                "source_url": url,
                "source_updated_at": None,
                "collected_at": collected,
            }

        # Merge counts from local MCP inventory.duckdb if available (zero network cost).
        if include_inventory:
            inv_counts = _read_inventory_counts(inventory_path or inventory.store_path(False), warnings)
            for key, count in inv_counts.items():
                if key in tracked:
                    tracked[key]["inventory_listings"] = count
                elif count >= 2:
                    eco, pkg = key
                    url = (f"https://www.npmjs.com/package/{quote(pkg, safe='/@')}" if eco == "npm"
                           else f"https://pypi.org/project/{quote(pkg, safe='')}/")
                    tracked[key] = {
                        "ecosystem": eco,
                        "package": pkg,
                        "role": "inventory_seed",
                        "categories": {"mcp"},
                        "dependents": set(),
                        "inventory_listings": count,
                        "monthly_downloads": None,
                        "latest_version": None,
                        "source_url": url,
                        "source_updated_at": None,
                        "collected_at": collected,
                    }

        if fetch_downloads:
            npm_names = sorted(pkg for eco, pkg in tracked if eco == "npm")
            if npm_names:
                dl_map = _fetch_npm_downloads(client, npm_names, warnings)
                for pkg, count in dl_map.items():
                    if ("npm", pkg) in tracked:
                        tracked[("npm", pkg)]["monthly_downloads"] = count

    packages = []
    for entry in tracked.values():
        packages.append({
            "ecosystem": entry["ecosystem"],
            "package": entry["package"],
            "role": entry["role"],
            "categories": sorted(entry["categories"]),
            "dependent_count": len(entry["dependents"]),
            "dependents": sorted(entry["dependents"]),
            "inventory_listings": entry["inventory_listings"],
            "monthly_downloads": entry["monthly_downloads"],
            "latest_version": entry["latest_version"],
            "source_url": entry["source_url"],
            "source_updated_at": entry["source_updated_at"],
            "collected_at": entry["collected_at"],
        })
    return packages, warnings


def _summarize_ranges(affected):
    parts = []
    versions = affected.get("versions")
    if isinstance(versions, list) and versions:
        sample = ", ".join(str(v) for v in versions[:4])
        if len(versions) > 4:
            sample += f" (+{len(versions) - 4} more)"
        parts.append(f"versions: {sample}")
    for rng in affected.get("ranges") or []:
        if not isinstance(rng, dict):
            continue
        events = []
        for event in rng.get("events") or []:
            if isinstance(event, dict):
                events.extend(f"{k} {v}" for k, v in event.items())
        if events:
            parts.append(", ".join(events))
    return parts


def _match_catalog(eco, names, warnings):
    path = catalog.CATALOGS[eco]
    cmd = f"{eco.lower()}-refresh"
    if not path.exists():
        warnings.append(f"No {eco} catalog. Run {cmd}")
        return {"collected": None, "checked": None, "warnings": [f"No {eco} catalog"]}, []
    eco_warnings = []
    if path.with_suffix(".pending").exists():
        eco_warnings.append("Latest refresh failed or is unfinished")
    try:
        with duckdb.connect(str(path), read_only=True) as db:
            meta = catalog.metadata(db)
            if meta.get("ecosystem", "npm") != eco:
                raise ValueError("Unexpected catalog ecosystem")
            checked = meta.get("checked", meta["collected"])
            if datetime.now(UTC) - datetime.fromisoformat(checked) > timedelta(hours=48):
                eco_warnings.append(f"Stale {eco} catalog. Run {cmd}")
            records = list(catalog.lookup(db, names))
        warnings.extend(f"{eco}: {w}" for w in eco_warnings)
        return meta | {"checked": checked, "warnings": eco_warnings}, records
    except (duckdb.Error, OSError, TypeError, ValueError, KeyError):
        warnings.append(f"Unreadable {eco} catalog. Run {cmd}")
        return {"collected": None, "checked": None, "warnings": [f"Unreadable {eco} catalog"]}, []


def _build_findings(packages, warnings, *, demo=False, demo_records=None, lookup=None):
    observed_at = now()
    pkg_map = {(p["ecosystem"], p["package"]): p for p in packages}
    synthetic_report = {"findings": [], "incomplete": False}
    catalogs_meta = {}

    grouped_findings: dict[tuple[str, str, str], dict] = {}
    for eco in ("npm", "PyPI"):
        names = {p["package"] for p in packages if p["ecosystem"] == eco}
        if not names:
            continue
        if demo:
            meta = {"source": "watchlist demo fixture", "collected": observed_at,
                    "checked": observed_at, "warnings": []}
            records = [(r["group_id"], r["record"]) for r in (demo_records or []) if r["ecosystem"] == eco]
        else:
            meta, records = _match_catalog(eco, names, warnings)
        catalogs_meta[eco] = meta
        for group, record in records:
            for pkg, affected in catalog.entries(record, eco):
                if (eco, pkg) not in pkg_map:
                    continue
                key = (eco, pkg, group)
                entry = grouped_findings.setdefault(key, {
                    "ecosystem": eco,
                    "package": pkg,
                    "group": group,
                    "version": "any",
                    "sources": {},
                    "ranges": set(),
                })
                rid = record["id"]
                src = entry["sources"].setdefault(rid, {
                    "id": rid,
                    "url": None if demo else OSV_WEB + quote(rid, safe=""),
                    "aliases": sorted(record.get("aliases", [])),
                    "published": record.get("published"),
                    "modified": record.get("modified"),
                    "summary": record.get("summary"),
                    "matches": [],
                    "cvss": [],
                    "malicious_report": triage.malicious_report(record),
                })
                for score in triage.severity(record, affected):
                    if score not in src["cvss"]:
                        src["cvss"].append(score)
                entry["ranges"].update(_summarize_ranges(affected))

    range_by_key = {}
    for key, entry in sorted(grouped_findings.items()):
        range_by_key[key] = sorted(entry["ranges"])[:8]
        synthetic_report["findings"].append({
            "ecosystem": entry["ecosystem"],
            "package": entry["package"],
            "group": entry["group"],
            "version": entry["version"],
            "sources": [entry["sources"][k] for k in sorted(entry["sources"])],
        })

    if lookup is None:
        triage.enrich(synthetic_report, demo=demo)
    else:
        triage.enrich(synthetic_report, demo=demo, lookup=lookup)

    rows = []
    for item in synthetic_report["findings"]:
        eco, pkg, group = item["ecosystem"], item["package"], item["group"]
        meta_pkg = pkg_map[(eco, pkg)]
        sources = item["sources"]
        published = sorted(s["published"] for s in sources if isinstance(s.get("published"), str))
        modified = sorted(s["modified"] for s in sources if isinstance(s.get("modified"), str))
        cves = sorted({e["cve"] for e in item["evidence"] if e.get("cve")})
        driver = item["driver"]
        cvss = driver.get("cvss")
        primary_source = sources[0]
        summary = next((s["summary"] for s in sources if s.get("summary")), None)
        rows.append({
            "finding_id": f"{eco}:{pkg}:{group}",
            "ecosystem": eco,
            "package": pkg,
            "group_id": group,
            "priority": item["priority"],
            "priority_rank": triage.ORDER.index(item["priority"]),
            "reason": item["reason"],
            "cves": cves,
            "malicious": item["malicious"],
            "kev": driver.get("kev"),
            "epss": driver.get("epss"),
            "cvss_score": cvss["score"] if cvss else None,
            "cvss_version": cvss["version"] if cvss else None,
            "summary": summary,
            "affected_ranges": range_by_key[(eco, pkg, group)],
            "source_ids": [s["id"] for s in sources],
            "source_url": None if demo else primary_source["url"],
            "published_at": published[-1] if published else None,
            "modified_at": modified[-1] if modified else None,
            "observed_at": observed_at,
            "categories": meta_pkg["categories"],
            "role": meta_pkg["role"],
            "dependent_count": meta_pkg["dependent_count"],
            "dependents": meta_pkg["dependents"],
            "monthly_downloads": meta_pkg["monthly_downloads"],
        })
    return rows, synthetic_report.get("feeds", {}), catalogs_meta, observed_at


def _load_fixture():
    data = json.loads(DEMO_FIXTURE.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("packages"), list):
        raise ValueError("Invalid watchlist demo fixture")
    return data


def _build_demo_data():
    fixture = _load_fixture()
    collected = fixture["collected_at"]
    packages = [dict(pkg, collected_at=collected) for pkg in fixture["packages"]]
    kev_set = set(fixture.get("kev", []))
    epss_map = fixture.get("epss", {})

    def demo_lookup(feed, cves, *, demo=False):
        meta = {"date": fixture["feed_date"], "collected": collected,
                "source": "watchlist demo fixture", "warnings": []}
        if feed == "kev":
            return meta, {c: 1 for c in cves if c in kev_set}
        return meta, {c: epss_map[c] for c in cves if c in epss_map}

    findings, feeds_meta, catalogs_meta, observed_at = _build_findings(
        packages, [], demo=True, demo_records=fixture.get("advisories", []), lookup=demo_lookup)
    # Attach advisory counts & highest priority to packages.
    _annotate_packages(packages, findings)
    meta = _make_snapshot(packages, findings, feeds_meta, catalogs_meta, [], observed_at, mode="demo")
    return meta, packages, findings


def _annotate_packages(packages, findings):
    by_pkg = defaultdict(list)
    for f in findings:
        by_pkg[(f["ecosystem"], f["package"])].append(f)
    for pkg in packages:
        hits = by_pkg.get((pkg["ecosystem"], pkg["package"]), [])
        pkg["advisory_count"] = len(hits)
        if hits:
            best = min(hits, key=lambda h: h["priority_rank"])
            pkg["highest_priority"] = best["priority"]
        else:
            pkg["highest_priority"] = None


def _make_snapshot(packages, findings, feeds_meta, catalogs_meta, warnings, observed_at, *, mode):
    by_priority = defaultdict(int)
    by_category = defaultdict(int)
    by_ecosystem = defaultdict(int)
    by_role = defaultdict(int)
    for p in packages:
        by_role[p["role"]] += 1
        by_ecosystem[p["ecosystem"]] += 1
        for cat in p["categories"]:
            by_category[cat] += 1
    for f in findings:
        by_priority[f["priority"]] += 1
    return {
        "mode": mode,
        "scope": "package_advisory",
        "policy": triage.POLICY,
        "collected": observed_at,
        "checked": observed_at,
        "feeds": feeds_meta,
        "catalogs": catalogs_meta,
        "warnings": warnings,
        "counts": {
            "packages": len(packages),
            "findings": len(findings),
            "by_role": dict(by_role),
            "by_ecosystem": dict(by_ecosystem),
            "by_category": dict(by_category),
            "by_priority": {p: by_priority.get(p, 0) for p in triage.ORDER},
        },
        "priorities": list(triage.ORDER),
        "categories": list(VALID_CATEGORIES),
    }


def _write_db(path, meta, packages, findings, folder=None):
    def _build(work):
        tmp = work / "watchlist.duckdb"
        with duckdb.connect(str(tmp)) as db:
            db.execute(SCHEMA)
            write_metadata(db, meta)
            if packages:
                db.executemany(
                    "INSERT INTO watchlist_packages VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    [(
                        p["ecosystem"], p["package"], p["role"], json.dumps(p["categories"]),
                        p["dependent_count"], json.dumps(p["dependents"]),
                        p["inventory_listings"], p["monthly_downloads"], p["latest_version"],
                        p["source_url"], p["source_updated_at"], p["collected_at"],
                        p["advisory_count"], p["highest_priority"],
                    ) for p in packages],
                )
            if findings:
                db.executemany(
                    "INSERT INTO watchlist_findings VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    [(
                        f["finding_id"], f["ecosystem"], f["package"], f["group_id"],
                        f["priority"], f["priority_rank"], f["reason"],
                        json.dumps(f["cves"]), json.dumps(f["malicious"]),
                        f["kev"], f["epss"], f["cvss_score"], f["cvss_version"],
                        f["summary"], json.dumps(f["affected_ranges"]), json.dumps(f["source_ids"]),
                        f["source_url"], f["published_at"], f["modified_at"], f["observed_at"],
                        json.dumps(f["categories"]), f["role"], f["dependent_count"],
                        json.dumps(f["dependents"]), f["monthly_downloads"],
                    ) for f in findings],
                )
        tmp.replace(path)

    if folder is not None:
        _build(folder)
    else:
        with staging(path) as work:
            _build(work)


def refresh(*, offline=False, fetch_downloads=True, include_inventory=True,
            transport=None, path=None, inventory_path=None, max_shared=150):
    """Discover widely used MCP/agent dependencies, match local OSV/KEV/EPSS, and save atomically."""
    target = Path(path) if path else store_path(offline)
    with staging(target) as folder:
        if offline:
            meta, packages, findings = _build_demo_data()
            _write_db(target, meta, packages, findings, folder=folder)
            return meta
        packages, warnings = _discover_live(
            fetch_downloads=fetch_downloads,
            include_inventory=include_inventory,
            transport=transport,
            inventory_path=inventory_path,
            max_shared=max_shared,
        )
        findings, feeds_meta, catalogs_meta, observed_at = _build_findings(packages, warnings, demo=False)
        _annotate_packages(packages, findings)
        meta = _make_snapshot(packages, findings, feeds_meta, catalogs_meta, warnings, observed_at, mode="live")
        _write_db(target, meta, packages, findings, folder=folder)
        return meta


def _row_to_package(row, cols):
    item = dict(zip(cols, row, strict=True))
    item["categories"] = json.loads(item["categories"])
    item["dependents"] = json.loads(item["dependents"])
    return item


def _row_to_finding(row, cols):
    item = dict(zip(cols, row, strict=True))
    for field in ("cves", "malicious", "affected_ranges", "source_ids", "categories", "dependents"):
        item[field] = json.loads(item[field])
    return item


def summary(path=None, *, demo=False):
    target = Path(path) if path else store_path(demo)
    with duckdb.connect(str(target), read_only=True) as db:
        return metadata(db)


def list_packages(path=None, *, demo=False, category=None, ecosystem=None, role=None, q=None, limit=50):
    target = Path(path) if path else store_path(demo)
    with duckdb.connect(str(target), read_only=True) as db:
        result = db.execute(
            "SELECT * FROM watchlist_packages ORDER BY dependent_count DESC, "
            "coalesce(monthly_downloads, -1) DESC, advisory_count DESC, ecosystem, package"
        )
        cols = [c[0] for c in result.description]
        items = [_row_to_package(row, cols) for row in result.fetchall()]
    return _filter_packages(items, category=category, ecosystem=ecosystem, role=role, q=q, limit=limit)


def list_findings(path=None, *, demo=False, category=None, ecosystem=None, priority=None,
                  role=None, since=None, q=None, sort="priority", limit=100):
    target = Path(path) if path else store_path(demo)
    with duckdb.connect(str(target), read_only=True) as db:
        result = db.execute("SELECT * FROM watchlist_findings")
        cols = [c[0] for c in result.description]
        items = [_row_to_finding(row, cols) for row in result.fetchall()]
    return _filter_findings(items, category=category, ecosystem=ecosystem, priority=priority,
                            role=role, since=since, q=q, sort=sort, limit=limit)


def _filter_packages(items, *, category=None, ecosystem=None, role=None, q=None, limit=50):
    needle = q.strip().lower() if q else ""
    out = []
    for item in items:
        if category and category != "all" and category not in item["categories"]:
            continue
        if ecosystem and ecosystem != "all" and item["ecosystem"].lower() != ecosystem.lower():
            continue
        if role and role != "all" and item["role"] != role:
            continue
        if needle and needle not in item["package"].lower():
            continue
        out.append(item)
    return out[:max(1, limit)]


def _filter_findings(items, *, category=None, ecosystem=None, priority=None, role=None,
                     since=None, q=None, sort="priority", limit=100):
    needle = q.strip().lower() if q else ""
    since_clean = since.strip() if since else ""
    if since_clean and not DATE_PREFIX.fullmatch(since_clean):
        raise ValueError("Invalid --since date (use YYYY-MM-DD)")
    out = []
    for item in items:
        if category and category != "all" and category not in item["categories"]:
            continue
        if ecosystem and ecosystem != "all" and item["ecosystem"].lower() != ecosystem.lower():
            continue
        if priority and priority != "all" and item["priority"].lower() != priority.lower():
            continue
        if role and role != "all" and item["role"] != role:
            continue
        if since_clean and (not item.get("published_at") or item["published_at"][:len(since_clean)] < since_clean):
            continue
        if needle:
            hay = " ".join([
                item["package"], item["group_id"], item.get("summary") or "",
                " ".join(item["cves"]), " ".join(item["source_ids"]),
            ]).lower()
            if needle not in hay:
                continue
        out.append(item)

    if sort == "recent":
        out.sort(key=lambda f: (f.get("published_at") or "", -f["priority_rank"], f["dependent_count"]),
                 reverse=True)
    elif sort == "popular":
        out.sort(key=lambda f: (-f["dependent_count"], -(f.get("monthly_downloads") or -1),
                                f["priority_rank"], f["package"]))
    else:
        out.sort(key=lambda f: (f["priority_rank"], -(f["cvss_score"] if f["cvss_score"] is not None else -1),
                                -(f["epss"] if f["epss"] is not None else -1),
                                -f["dependent_count"], -(f.get("monthly_downloads") or -1),
                                f["ecosystem"], f["package"], f["group_id"]))
    return out[:max(1, limit)]


def view(*, demo=False, category=None, ecosystem=None, priority=None, role=None,
         since=None, q=None, sort="priority", limit=100):
    """Return a combined JSON-ready snapshot for the local dashboard."""
    path = store_path(demo)
    if not demo and path.exists():
        meta = summary(path)
        packages = list_packages(path, category=category, ecosystem=ecosystem, role=role, q=q, limit=50)
        findings = list_findings(path, category=category, ecosystem=ecosystem, priority=priority,
                                 role=role, since=since, q=q, sort=sort, limit=limit)
        return {"demo": False, "meta": meta, "packages": packages, "findings": findings}
    meta, all_packages, all_findings = _build_demo_data()
    packages = _filter_packages(all_packages, category=category, ecosystem=ecosystem, role=role, q=q, limit=50)
    findings = _filter_findings(all_findings, category=category, ecosystem=ecosystem, priority=priority,
                                role=role, since=since, q=q, sort=sort, limit=limit)
    return {"demo": True, "meta": meta, "packages": packages, "findings": findings}
