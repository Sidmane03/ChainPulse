"""Local reports and immutable scan observations for npm projects."""

import json
from collections import defaultdict
from pathlib import Path
from urllib.parse import quote
from uuid import NAMESPACE_URL, uuid4, uuid5

import duckdb

from . import catalog, triage
from .npm import dependencies, match
from .sample import SOURCE, load_demo
from .store import now

HISTORY = Path(".chainpulse/history.duckdb")


def _candidates(names, demo):
    if demo:
        records = load_demo()
        groups = catalog.alias_groups((key, r.get("aliases", [])) for key, r in records.items())
        return ({"source": "demo", "collected": "2026-12-24", "active": len(records)},
                [(groups.get(k, k), r) for k, r in records.items() if not r.get("withdrawn")])
    if not catalog.CATALOG.exists():
        raise ValueError("No npm catalog. Run npm-refresh first or use --demo for the limited sample.")
    with duckdb.connect(str(catalog.CATALOG), read_only=True) as db:
        return catalog.metadata(db), list(catalog.lookup(db, names))


def _findings(name, version, candidates):
    grouped = defaultdict(dict)
    warnings = set()
    for group, record, affected in candidates:
        evidence, gap = match(version, affected)
        key = record["id"]
        if gap:
            warnings.add(f"{key}: {gap}")
        if evidence:
            source = grouped[group].setdefault(key, {
                "id": key, "url": SOURCE + quote(key, safe=""),
                "aliases": sorted(record.get("aliases", [])),
                "published": record.get("published"), "modified": record.get("modified"),
                "summary": record.get("summary"), "matches": [],
                "cvss": [], "malicious_report": triage.malicious_report(record),
            })
            source["matches"].append(evidence)
            for score in triage.severity(record, affected):
                if score not in source["cvss"]:
                    source["cvss"].append(score)
    findings = []
    for group, sources in sorted(grouped.items()):
        findings.append({"group": group, "package": name, "version": version,
                         "sources": [sources[key] for key in sorted(sources)]})
    return findings, sorted(warnings)


def _save(report):
    HISTORY.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(HISTORY)) as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS scans (
                scan_id VARCHAR PRIMARY KEY, project_id VARCHAR, observed_at VARCHAR, report VARCHAR
            )
        """)
        db.execute("INSERT INTO scans VALUES (?, ?, ?, ?)",
                   [report["scan_id"], report["project_id"], report["observed_at"],
                    json.dumps(report, allow_nan=False)])


def scan(path: Path, *, project=None, demo=False):
    path = path.resolve()
    if path.stat().st_size > 64 * 1024 * 1024:
        raise ValueError("Lockfile exceeds 64 MiB")
    lock = json.loads(path.read_text(encoding="utf-8-sig"))
    rows, skipped = dependencies(lock)
    names = {key[0] for key in rows}
    meta, records = _candidates(names, demo)
    by_name = defaultdict(list)
    for group, record in records:
        for package, affected in catalog.npm_entries(record):
            if package in names:
                by_name[package].append((group, record, affected))

    observations = []
    findings = []
    incomplete = bool(skipped) or not rows
    for (name, version), paths in sorted(rows.items()):
        matches, warnings = _findings(name, version, by_name[name])
        observations.append({"ecosystem": "npm", "package": name, "version": version,
                             "paths": paths, "matches": len(matches), "warnings": warnings})
        findings.extend(matches)
        incomplete |= bool(warnings)
    report = {
        "scan_id": str(uuid4()), "observed_at": now(),
        "project_id": project or str(uuid5(NAMESPACE_URL, path.parent.as_uri())),
        "project_type": "npm", "input": str(path), "catalog": meta,
        "coverage": "limited demo" if demo else "npm snapshot",
        "incomplete": incomplete or demo, "dependencies": observations,
        "skipped": skipped, "findings": findings,
    }
    triage.enrich(report, demo=demo)
    _save(report)
    return report


def lines(report):
    """Yield human-readable report lines. The CLI sanitizes each before display."""
    yield f"ChainPulse | {report['project_id']} | {report['coverage']}"
    yield f"Observed {report['observed_at']} | catalog collected {report['catalog']['collected']}"
    yield (f"{len(report['dependencies'])} package versions | {len(report['findings'])} findings"
           f" | {len(report['skipped'])} skipped entries")
    if report["incomplete"]:
        yield "Incomplete coverage. Absence of findings does not establish safety."
    yield from triage.header(report)
    for item in report["findings"]:
        yield f"[{item['priority']}] {item['package']}@{item['version']}  {item['group']}"
        yield from triage.explain(item)
        for source in item["sources"]:
            yield f"  {source['url']}  {source['summary'] or '(no summary)'}"
            for evidence in source["matches"]:
                if "listed" in evidence:
                    yield f"    Listed version {evidence['listed']}"
                else:
                    yield "    " + ", ".join(f"{k} {v}" for event in evidence["events"]
                                             for k, v in event.items())
    for item in report["dependencies"]:
        for warning in item["warnings"]:
            yield f"Unchecked: {item['package']}@{item['version']} {warning}"
    for item in report["skipped"]:
        yield f"Skipped {item['path']}: {item['reason']}"
