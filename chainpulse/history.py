"""Read saved project evidence without re-running a match or changing a snapshot."""

import json
from collections import Counter
from datetime import datetime

import duckdb

from . import report, triage


def projects():
    if not report.HISTORY.exists():
        return []
    with duckdb.connect(str(report.HISTORY), read_only=True) as db:
        return [row[0] for row in db.execute("""
            SELECT project_id FROM scans GROUP BY project_id
            ORDER BY max(observed_at) DESC, project_id
        """).fetchall()]


def read(project):
    if not report.HISTORY.exists():
        return []
    with duckdb.connect(str(report.HISTORY), read_only=True) as db:
        rows = db.execute("SELECT report FROM scans WHERE project_id = ?", [project])
        return [json.loads(row[0]) for row in rows.fetchall()]


def _identities(item):
    ids = {item["group"]}
    for source in item["sources"]:
        ids.add(source["id"])
        ids.update(source["aliases"])
    return {(item["ecosystem"], item["package"], item["version"], key) for key in ids}


def _index(findings):
    return set().union(*map(_identities, findings))


def compare(before, after):
    """Return row indexes into each original ranking, even after alias merges or splits."""
    if before["project_id"] != after["project_id"] or before["incomplete"] or after["incomplete"]:
        raise ValueError("Compare complete scans of the same project")
    old, new = before["findings"], after["findings"]
    past, current = _index(old), _index(new)
    changes = {"new": [], "persistent": [], "gone": []}
    for i, item in enumerate(new):
        key = "new" if past.isdisjoint(_identities(item)) else "persistent"
        changes[key].append(i)
    changes["gone"] = [i for i, item in enumerate(old) if current.isdisjoint(_identities(item))]
    return changes


def timeline(project, reports, selected=None):
    """Summarize all scans but send detailed evidence only for the selected scan."""
    rows = [r for r in reports if r["project_id"] == project]
    rows.sort(key=lambda r: (datetime.fromisoformat(r["observed_at"]), r["scan_id"]))
    result = {"project": project, "legacy": 0, "scans": [], "report": None}
    previous = None
    for row in rows:
        if "coverage_counts" not in row or "policy" not in row:
            result["legacy"] += 1
            continue
        summary = {key: row[key] for key in ("scan_id", "observed_at", "incomplete", "project_type")}
        if not row["incomplete"]:
            counts = Counter(item["priority"] for item in row["findings"])
            summary["counts"] = {key: counts[key] for key in triage.ORDER}
            if previous:
                summary["before"] = previous["scan_id"]
                summary["changes"] = compare(previous, row)
                summary["scope_changed"] = previous["project_type"] != row["project_type"]
            previous = row
        result["scans"].append(summary)
        if selected is None or row["scan_id"] == selected:
            result["report"] = row
    if selected is not None and not result["report"]:
        raise ValueError("Scan unavailable for this project")
    return result
