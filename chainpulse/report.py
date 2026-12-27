"""Local reports and immutable scan observations for npm and PyPI projects."""

import json
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import quote
from uuid import NAMESPACE_URL, uuid4, uuid5

import duckdb

from . import catalog, npm, pypi, triage
from .sample import SOURCE, load_demo
from .store import now

HISTORY = Path(".chainpulse/history.duckdb")
FILENAMES = {"npm": "package-lock.json", "PyPI": "requirements.txt"}
INPUT_LIMIT = 64 * 1024 * 1024


def unique_keys(pairs):
    """Reject ambiguous JSON instead of silently dropping an earlier dependency."""
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate JSON key in scan input")
    return obj


def _candidates(ecosystem, names, demo):
    if demo:
        records = load_demo()
        groups = catalog.alias_groups((key, r.get("aliases", [])) for key, r in records.items())
        return ({"source": "demo", "collected": "2026-12-24", "active": len(records), "warnings": []},
                [(groups.get(k, k), r) for k, r in records.items() if not r.get("withdrawn")])
    path = catalog.CATALOGS[ecosystem]
    command = ecosystem.lower() + "-refresh"
    warnings = []
    if path.with_suffix(".pending").exists():
        warnings.append("Latest refresh failed or is unfinished")
    try:
        if not path.exists():
            raise FileNotFoundError
        with duckdb.connect(str(path), read_only=True) as db:
            meta = catalog.metadata(db)
            if meta.get("ecosystem", "npm") != ecosystem:
                raise ValueError("Unexpected catalog")
            checked = meta.get("checked", meta["collected"])
            if datetime.now(UTC) - datetime.fromisoformat(checked) > timedelta(hours=48):
                warnings.append(f"Stale {ecosystem} catalog. Run {command}")
            records = list(catalog.lookup(db, names))
        return meta | {"checked": checked, "warnings": warnings}, records
    except FileNotFoundError:
        warnings.append(f"No {ecosystem} catalog. Run {command}")
    except (duckdb.Error, OSError, TypeError, ValueError, KeyError):
        warnings.append(f"Unreadable {ecosystem} catalog. Run {command}")
    return {"collected": None, "checked": None, "warnings": warnings}, None


def _findings(ecosystem, name, version, candidates):
    match = pypi.match if ecosystem == "PyPI" else npm.match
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
        findings.append({"ecosystem": ecosystem, "group": group, "package": name, "version": version,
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


def new_report(project, references, observed_at, *, demo=False):
    kind = "mixed" if len(references) > 1 else next(iter(references))
    return {
        "scan_id": str(uuid4()), "observed_at": observed_at,
        "project_id": project,
        "project_type": kind, "input": next(iter(references.values())), "inputs": references,
        "coverage": "limited demo" if demo else f"{kind} snapshot",
        "catalogs": {}, "coverage_counts": {}, "incomplete": demo,
        "dependencies": [], "skipped": [], "findings": [],
    }


def add_dependencies(report, ecosystem, rows, skipped, meta, records):
    """Match one ecosystem and append its evidence and coverage to this scan."""
    by_name = defaultdict(list)
    for group, record in records or []:
        for package, affected in catalog.entries(record, ecosystem):
            by_name[package].append((group, record, affected))

    counts = {"versions": len(rows), "checked": 0, "uncertain": 0, "unchecked": 0,
              "skipped": len(skipped)}
    for (name, version), paths in sorted(rows.items()):
        matches, warnings = _findings(ecosystem, name, version, by_name[name])
        if records is None:
            status = "unchecked"
            warnings.append("Advisory catalog unavailable")
        else:
            status = "uncertain" if warnings else "checked"
        counts[status] += 1
        report["dependencies"].append({
            "ecosystem": ecosystem, "package": name, "version": version, "paths": paths,
            "matches": len(matches), "warnings": warnings, "status": status,
        })
        report["findings"].extend(matches)
    report["skipped"].extend(entry | {"ecosystem": ecosystem} for entry in skipped)
    report["catalogs"][ecosystem] = meta
    report["coverage_counts"][ecosystem] = counts
    if not rows or skipped or meta["warnings"] or counts["uncertain"] or counts["unchecked"]:
        report["incomplete"] = True
    # Preserve the primary catalog field used by older npm clients.
    report.setdefault("catalog", meta)


def _read(path, ecosystem):
    with path.open("rb") as source:
        data = source.read(INPUT_LIMIT + 1)
    if len(data) > INPUT_LIMIT:
        raise ValueError(f"{ecosystem} input exceeds 64 MiB")
    return data.decode("utf-8-sig")


def scan(path: Path | None = None, *, requirements=None, project=None, demo=False, input_names=False):
    if path and path.name.lower() == "requirements.txt":
        if requirements:
            raise ValueError("Supply only one requirements file")
        path, requirements = None, path
    inputs = {}
    if path:
        inputs["npm"] = path.resolve()
    if requirements:
        inputs["PyPI"] = requirements.resolve()
    if not inputs:
        raise ValueError("Supply package-lock.json or --requirements requirements.txt")
    if demo and requirements:
        raise ValueError("The limited --demo only covers npm. Use python -m examples.coverage_demo")
    primary = next(iter(inputs.values()))
    project = project or str(uuid5(NAMESPACE_URL, primary.parent.as_uri()))
    references = {key: file.name if input_names else str(file) for key, file in inputs.items()}
    return scan_inputs(inputs, project, references=references, demo=demo)


def scan_inputs(inputs: dict[str, Path | str], project, *, references=None, demo=False):
    """Use paths from the CLI or text from the dashboard. Never open a browser-supplied path."""
    if references is None:
        references = {key: FILENAMES[key] for key in inputs}
    report = new_report(project, references, now(), demo=demo)
    for ecosystem, source in inputs.items():
        text = _read(source, ecosystem) if isinstance(source, Path) else source.removeprefix("\ufeff")
        if ecosystem == "PyPI":
            rows, skipped = pypi.dependencies(text)
        else:
            rows, skipped = npm.dependencies(json.loads(text, object_pairs_hook=unique_keys))
        meta, records = _candidates(ecosystem, {name for name, _ in rows}, demo)
        add_dependencies(report, ecosystem, rows, skipped, meta, records)
    if not any(meta["collected"] for meta in report["catalogs"].values()):
        raise ValueError(". ".join(w for meta in report["catalogs"].values() for w in meta["warnings"]))
    triage.enrich(report, demo=demo)
    _save(report)
    return report


def lines(report):
    """Yield human-readable report lines. The CLI sanitizes each before display."""
    yield f"ChainPulse | {report['project_id']} | {report['coverage']}"
    yield f"Observed {report['observed_at']}"
    for ecosystem, counts in report["coverage_counts"].items():
        meta = report["catalogs"][ecosystem]
        yield (f"{ecosystem} | {counts['checked']} checked | {counts['uncertain']} uncertain"
               f" | {counts['unchecked']} unchecked | {counts['skipped']} skipped entries")
        yield (f"  OSV collected {meta['collected'] or 'unknown'}"
               f" | last checked {meta.get('checked') or 'unknown'}")
        if not counts["versions"]:
            yield f"  No supported {ecosystem} versions found"
        for warning in meta["warnings"]:
            yield f"  Warning ({ecosystem}): {warning}"
    yield (f"{len(report['dependencies'])} package versions | {len(report['findings'])} findings"
           f" | {len(report['skipped'])} skipped entries")
    if report["incomplete"]:
        yield "Incomplete coverage. Absence of findings does not establish safety."
    else:
        yield "Complete coverage of the supported inputs."
    yield from triage.header(report)
    yield from _finding_lines(report["findings"])
    for item in report["dependencies"]:
        for warning in item["warnings"]:
            yield f"{item['status'].capitalize()}: {item['ecosystem']} {item['package']}@{item['version']} {warning}"
    for item in report["skipped"]:
        yield f"Skipped {item['ecosystem']} {item['path']}: {item['reason']}"


def _finding_lines(findings):
    for item in findings:
        yield f"[{item['priority']}] {item['ecosystem']} {item['package']}@{item['version']}  {item['group']}"
        yield from triage.explain(item)
        for source in item["sources"]:
            yield f"  {source['url']}  {source['summary'] or '(no summary)'}"
            for evidence in source["matches"]:
                if "listed" in evidence:
                    yield f"    Listed version {evidence['listed']}"
                if "events" in evidence:
                    yield "    " + ", ".join(f"{k} {v}" for event in evidence["events"]
                                             for k, v in event.items())
