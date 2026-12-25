"""Three fictional Atlas Checkout scans using the normal offline pipeline."""

import json
import tempfile
import zipfile
from contextlib import chdir
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import patch

from chainpulse import catalog, feeds, history, report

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


class Clock(datetime):
    demo_day = 10

    @classmethod
    def now(cls, tz=None):
        return cls(2026, 12, cls.demo_day, 9, 30, tzinfo=UTC)


def stamp():
    return Clock.now().isoformat()


def prepare():
    scores = []
    for ecosystem, cases in CASES.items():
        with zipfile.ZipFile("sample.zip", "w") as archive:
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
                    scores.append(f"{key},{probability},0.9")
                    impact = "H" if probability >= 0.1 else "L"
                    entry["severity"] = [{"type": "CVSS_V3", "score":
                        f"CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:{impact}/I:{impact}/A:N"}]
                    entry["published"] = "2026-11-28T12:00:00Z"
                archive.writestr(key + ".json", json.dumps(entry))
                if name == "relay-router":
                    entry.update(id="DEMO-ROUTER", aliases=[key])
                    archive.writestr("DEMO-ROUTER.json", json.dumps(entry))
        catalog.refresh_catalog(Path("sample.zip"), ecosystem=ecosystem)
    Path("kev.json").write_text(json.dumps({"dateReleased": stamp(), "count": 1,
                                            "vulnerabilities": [{"cveID": "CVE-0000-1001"}]}))
    Path("epss.csv").write_text(f"#model_version:demo,score_date:{stamp()}\n"
                                "cve,epss,percentile\n" + "\n".join(scores))
    feeds.refresh("kev", "kev.json")
    feeds.refresh("epss", "epss.csv")


def scan(day):
    Clock.demo_day = day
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
    lock, req = Path("package-lock.json"), Path("requirements.txt")
    lock.write_text(json.dumps({"lockfileVersion": 3, "packages": packages}))
    req.write_text("\n".join(pins))
    report.scan(lock, requirements=req, project=PROJECT, input_names=True)


def build():
    # Run before the server starts. No process-wide overrides survive fixture creation.
    with (tempfile.TemporaryDirectory() as folder, chdir(folder),
          patch.object(report, "datetime", Clock), patch.object(feeds, "datetime", Clock),
          patch.object(report, "now", stamp), patch.object(catalog, "now", stamp),
          patch.object(feeds, "now", stamp)):
        Clock.demo_day = 10
        prepare()
        for day in (10, 11, 12):
            scan(day)
        return history.read(PROJECT)


if __name__ == "__main__":
    data = history.timeline(PROJECT, build())
    print("Limited synthetic example. All dates, identifiers and evidence are fictional.")
    for row in data["scans"]:
        print(row["observed_at"], row.get("counts", "Incomplete - skipped for comparison"))
    for key, indexes in data["scans"][-1]["changes"].items():
        print(key, len(indexes))
