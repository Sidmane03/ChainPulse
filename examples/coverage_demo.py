"""Synthetic npm + PyPI scans in a disposable directory. No downloads."""

import json
import tempfile
import zipfile
from contextlib import chdir
from pathlib import Path

from chainpulse import catalog, feeds, report
from chainpulse.store import now


def prepare():
    for ecosystem, name, kind in (("npm", "demo-lib", "SEMVER"), ("PyPI", "Demo.Lib", "ECOSYSTEM")):
        affected = {"package": {"ecosystem": ecosystem, "name": name},
                    "ranges": [{"type": kind, "events": [{"introduced": "0"}, {"fixed": "2.0.0"}]}]}
        with zipfile.ZipFile("sample.zip", "w") as output:
            for key in ("DEMO-A", "DEMO-B"):
                record = {"id": key, "aliases": ["CVE-0000-0001"], "affected": [affected],
                          "modified": "2026-01-01T00:00:00Z", "summary": "Synthetic example"}
                output.writestr(key + ".json", json.dumps(record))
        catalog.refresh_catalog(Path("sample.zip"), ecosystem=ecosystem)

    # Use the run time solely to keep the synthetic snapshots fresh.
    stamp = now()
    Path("kev.json").write_text(json.dumps({"dateReleased": stamp, "count": 1,
                                          "vulnerabilities": [{"cveID": "CVE-0000-0002"}]}))
    Path("epss.csv").write_text(f"#model_version:demo,score_date:{stamp}\n"
                               "cve,epss,percentile\nCVE-0000-0001,0.2,0.9\n")
    feeds.refresh("kev", "kev.json")
    feeds.refresh("epss", "epss.csv")


def run(title, version, pins):
    lock, requirements = Path("package-lock.json"), Path("requirements.txt")
    lock.write_text(json.dumps({"lockfileVersion": 3, "packages": {
        "": {}, "node_modules/demo-lib": {"version": version}}}))
    requirements.write_text(pins)
    result = report.scan(lock, requirements=requirements, project="synthetic-coverage")
    print(f"\n{title}")
    for line in report.lines(result):
        print(line)
    return result


def main():
    print("Limited synthetic demonstration. All packages, advisory IDs and feed values are fictional.")
    with tempfile.TemporaryDirectory() as folder, chdir(folder):
        prepare()
        affected = run("Same name in two ecosystems", "1.0.0", "demo_lib==1.0.0\n")
        assert not affected["incomplete"] and len(affected["findings"]) == 2
        assert {item["ecosystem"] for item in affected["findings"]} == {"npm", "PyPI"}
        assert all(len(item["sources"]) == 2 for item in affected["findings"])
        pre = run("Python prerelease before the fix", "2.0.0", "demo_lib==2.0rc1\n")
        assert [item["ecosystem"] for item in pre["findings"]] == ["PyPI"]
        fixed = run("Complete zero at the fixed boundary", "2.0.0", "demo_lib==2.0\n")
        assert not fixed["incomplete"] and not fixed["findings"]
        partial = run("Incomplete zero with an unsupported constraint", "2.0.0", "demo_lib==2.0\nextra>=1\n")
        assert partial["incomplete"] and not partial["findings"]


if __name__ == "__main__":
    main()
