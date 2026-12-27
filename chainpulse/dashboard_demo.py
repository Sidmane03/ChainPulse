"""Build three fictional Atlas Checkout reports entirely in memory."""

from . import npm, pypi, report, triage

PROJECT = "Atlas Checkout"
# Package, recorded version, first fixed release, score, fictional advisory summary.
CASES = {
    "npm": [
        ("atlas-sync", "1.0.4", None, None, "This release contains an unexpected install script."),
        ("relay-router", "3.1.2", "3.1.5", 0.64, "A routing error can bypass access checks."),
        ("pixel-parser", "2.4.1", "2.5.0", 0.27, "Malformed images can interrupt processing."),
        ("cache-stream", "1.2.0", "1.3.0", 0.038, "Cached entries can be returned to the wrong session."),
        ("legacy-cart", "1.0.0", "2.0.0", 0.16, "Cart data can remain visible after logout."),
    ],
    "PyPI": [
        ("orbit-auth", "4.2.0", "4.2.3", 0.42, "Expired sessions can remain valid."),
        ("paper-render", "2.1.1", "2.2.0", 0.052, "An invalid document can stall rendering."),
        ("queue-tools", "1.6.0", None, None, "Retry logs can include private message data."),
        ("trace-utils", "1.4.2", "1.5.1", 0.003, "Unexpected inputs can produce excessive logs."),
    ],
}
COLLECTED = "2026-12-10T09:30:00+00:00"


def _evidence():
    catalogs = {}
    scores = {}
    for ecosystem, cases in CASES.items():
        records = []
        for index, (name, version, fix, probability, summary) in enumerate(cases):
            number = (1000 if ecosystem == "npm" else 2000) + index
            key = "MAL-0000-1" if name == "atlas-sync" else f"CVE-0000-{number}"
            affected: dict = {"package": {"name": name, "ecosystem": ecosystem}}
            if fix:
                kind = "SEMVER" if ecosystem == "npm" else "ECOSYSTEM"
                affected["ranges"] = [{"type": kind, "events": [
                    {"introduced": "0"}, {"fixed": fix}]}]
            else:
                affected["versions"] = [version]
            entry = {"id": key, "modified": "2026-12-01T12:00:00Z",
                     "affected": [affected], "summary": summary}
            if probability is not None:
                scores[key] = probability
                impact = "H" if probability >= 0.1 else "L"
                entry["severity"] = [{"type": "CVSS_V3", "score":
                    f"CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:{impact}/I:{impact}/A:N"}]
                entry["published"] = "2026-11-28T12:00:00Z"
            records.append((key, entry))
            if name == "relay-router":
                records.append((key, entry | {"id": "DEMO-ROUTER", "aliases": [key]}))
        catalogs[ecosystem] = records
    return catalogs, {"kev": {"CVE-0000-1001": 1}, "epss": scores}


def _inputs(day):
    packages = {"": {}, "node_modules/atlas-ui": {"version": "1.0.0"}}
    for name, version, fix, *_ in CASES["npm"]:
        if day == 10 and name == "atlas-sync":
            continue
        if name == "legacy-cart" and day > 10:
            version = fix
        packages["node_modules/" + name] = {"version": version}
    pins = [f"{name}=={version}" for name, version, *_ in CASES["PyPI"]
            if day > 10 or name != "orbit-auth"]
    pins.extend(["atlas-core==1.0.1", "atlas-config==2.0.0"])
    if day == 11:
        pins.append("other>=1")
    return {
        "npm": npm.dependencies({"lockfileVersion": 3, "packages": packages}),
        "PyPI": pypi.dependencies("\n".join(pins)),
    }


def build():
    catalogs, feeds = _evidence()

    def lookup(feed, cves, *, demo):
        values = feeds[feed]
        meta = {"source": "fictional", "collected": COLLECTED, "date": COLLECTED,
                "count": len(values), "warnings": []}
        return meta, values

    scans = []
    for day in (10, 11, 12):
        scan = report.new_report(PROJECT, report.FILENAMES.copy(), f"2026-12-{day}T09:30:00+00:00")
        for ecosystem, (rows, skipped) in _inputs(day).items():
            records = catalogs[ecosystem]
            meta = {"source": "fictional", "ecosystem": ecosystem, "active": len(records),
                    "withdrawn": 0, "collected": COLLECTED, "checked": COLLECTED, "warnings": []}
            report.add_dependencies(scan, ecosystem, rows, skipped, meta, records)
        triage.enrich(scan, lookup=lookup)
        scans.append(scan)
    return scans
