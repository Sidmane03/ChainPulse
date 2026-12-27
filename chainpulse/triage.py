"""Explainable triage. Rank individual CVEs before selecting a group driver."""

import re

from cvss import CVSS2, CVSS3, CVSS4
from cvss.exceptions import CVSSError

from . import feeds

POLICY = "triage-v1"
ORDER = ("Malicious", "Known exploited", "High", "Medium", "Review", "Low")
PARSERS = {"CVSS_V2": CVSS2, "CVSS_V3": CVSS3, "CVSS_V4": CVSS4}


def malicious_report(record):
    if not re.fullmatch(r"MAL-[0-9]{4}-[0-9]+", record["id"]):
        return None
    details = record.get("database_specific")
    entries = details.get("malicious-packages-origins") if isinstance(details, dict) else None
    origins = set()
    if isinstance(entries, list):
        for entry in entries:
            if isinstance(entry, dict) and isinstance(entry.get("source"), str):
                origins.add(entry["source"])
    return {"provider": "OpenSSF via OSV", "origins": sorted(origins)}


def severity(record, affected):
    """Package-specific vectors take precedence. Preserve unreadable evidence."""
    entries = affected.get("severity", record.get("severity", []))
    if not isinstance(entries, list):
        entries = [None]
    for entry in entries:
        if not isinstance(entry, dict):
            entry = {}
        kind, vector = entry.get("type"), entry.get("score")
        if not isinstance(kind, str) or not kind.startswith("CVSS"):
            continue
        result = {"source": record["id"], "type": kind, "vector": vector,
                  "version": None, "score": None}
        if kind in PARSERS and isinstance(vector, str) and len(vector) <= 1024:
            try:
                value = PARSERS[kind](vector).scores()[0]
                version = "2.0" if kind == "CVSS_V2" else vector.split("/", 1)[0].split(":")[1]
                result.update(version=version, score=float(value))
            except (CVSSError, ValueError, IndexError, KeyError, ArithmeticError):
                pass
        yield result


def _band(kev, probability):
    if kev:
        return "Known exploited"
    if probability is None:
        return "Review"
    if probability >= 0.1:
        return "High"
    if probability >= 0.01:
        return "Medium"
    return "Low"


def _rank(row):
    score = row["cvss"]["score"] if row["cvss"] else None
    p = row["epss"]
    return (ORDER.index(row["priority"]), -score if score is not None else 1,
            -p if p is not None else 1)


def _candidate(cve, sources, snapshots, kev, epss):
    listed = None
    if cve and snapshots["kev"]["date"]:
        listed = cve in kev
    probability = epss.get(cve)
    scores = [s for src in sources for s in src["cvss"] if s["score"] is not None]
    best = max(scores, key=lambda s: (s["version"], s["score"]), default=None)
    return {"cve": cve, "sources": [s["id"] for s in sources],
            "kev": listed, "kev_date": snapshots["kev"]["date"] if cve else None,
            "epss": probability, "score_date": snapshots["epss"]["date"] if probability is not None else None,
            "cvss": best, "priority": _band(listed, probability)}


def _reason(item, winner):
    if item["malicious"]:
        return "OpenSSF reported this package version as malicious via " + ", ".join(item["malicious"])
    if winner["kev"]:
        return f"CISA lists {winner['cve']} as exploited in the wild."
    if winner["epss"] is None:
        if not winner["cve"]:
            return "No matching CVE. Review the advisory directly."
        return f"Exploitation likelihood is unknown for {winner['cve']}. Review the evidence."
    return (f"{winner['cve']} has an estimated {winner['epss'] * 100:.5g}% chance of exploitation"
            " in 30 days. Severity ranks findings within this likelihood band.")


def enrich(report, *, demo=False, lookup=feeds.lookup):
    findings = report["findings"]
    cves = set()
    for item in findings:
        for src in item["sources"]:
            src["cves"] = sorted(key for key in {src["id"], *src["aliases"]} if feeds.CVE.fullmatch(key))
            cves.update(src["cves"])
    kev_meta, kev = lookup("kev", cves, demo=demo)
    epss_meta, epss = lookup("epss", cves, demo=demo)
    snapshots = {"kev": kev_meta, "epss": epss_meta}
    report.update(policy=POLICY, feeds=snapshots)
    if cves and (kev_meta["warnings"] or epss_meta["warnings"]):
        report["incomplete"] = True
    for item in findings:
        sources = item["sources"]
        item["malicious"] = [s["id"] for s in sources if s["malicious_report"]]
        grouped = {}
        for src in sources:
            for cve in src["cves"]:
                grouped.setdefault(cve, []).append(src)
        if not grouped:
            grouped[None] = sources
        candidates = [_candidate(key, group, snapshots, kev, epss)
                      for key, group in sorted(grouped.items())]
        winner = min(candidates, key=_rank)
        item.update(evidence=candidates, driver=winner,
                    priority="Malicious" if item["malicious"] else winner["priority"])
        item["reason"] = _reason(item, winner)
    findings.sort(key=lambda f: (ORDER.index(f["priority"]), *_rank(f["driver"]),
                                 f["package"], f["version"], f["group"], f["ecosystem"]))


def header(report):
    yield f"Policy {report['policy']} | malicious reports, known exploitation, then likelihood and severity"
    for feed, meta in report["feeds"].items():
        name = "CISA KEV" if feed == "kev" else "FIRST EPSS"
        yield f"{name} snapshot {meta['date'] or 'unknown'} | collected {meta['collected'] or 'unknown'}"
        for warning in meta["warnings"]:
            yield f"Warning ({name}): {warning}"


def _score(score):
    if not score or score["score"] is None:
        return "unknown"
    return f"{score['score']:.1f} (v{score['version']}, {score['source']})"


def explain(item):
    yield "  " + item["reason"]
    for row in item["evidence"]:
        listed = {None: "unknown", True: "listed", False: "not listed"}[row["kev"]]
        probability = "unknown" if row["epss"] is None else f"{row['epss'] * 100:.5g}%"
        label = " (drives rank)" if len(item["evidence"]) > 1 and row == item["driver"] else ""
        if row["kev_date"]:
            listed += f" ({row['kev_date']})"
        if row["score_date"]:
            probability += f" ({row['score_date']})"
        yield (f"  {row['cve'] or 'No CVE'}{label} | KEV {listed}"
               f" | EPSS {probability}"
               f" | CVSS {_score(row['cvss'])}")
    for src in item["sources"]:
        mal = src["malicious_report"]
        if mal and mal["origins"]:
            yield f"  {src['id']} reported by " + ", ".join(mal["origins"])
        for score in src["cvss"]:
            if score["score"] is None:
                yield f"  {src['id']} CVSS unknown (invalid or unsupported vector)"
            elif not any(score == row["cvss"] for row in item["evidence"]):
                yield f"  Additional CVSS {_score(score)}"
