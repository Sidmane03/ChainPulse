"""Run with python -m examples.triage_demo from the repository root."""

import json
import tempfile
import zipfile
from contextlib import chdir
from pathlib import Path

from chainpulse import catalog, feeds, report, triage

DATE = "2026-01-01T00:00:00Z"


def prepare():
    names = ["example-malicious", "example-known", "example-a", "example-b"]
    packages = {"": {}}
    with zipfile.ZipFile("example.zip", "w") as output:
        for index, name in enumerate(names):
            packages[f"node_modules/{name}"] = {"version": "1.0.0"}
            key = f"CVE-0000-000{index}" if index else "MAL-0000-1"
            record = {"id": key, "modified": DATE, "summary": "Synthetic example",
                      "affected": [{"package": {"ecosystem": "npm", "name": name},
                                    "versions": ["1.0.0"]}]}
            if index >= 2:
                impact = "C:L/I:L/A:N" if index == 2 else "C:H/I:H/A:H"
                record["severity"] = [{"type": "CVSS_V3",
                                       "score": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/" + impact}]
            output.writestr(key + ".json", json.dumps(record))
    catalog.refresh_catalog(Path("example.zip"))
    Path("package-lock.json").write_text(json.dumps({"lockfileVersion": 3, "packages": packages}))
    Path("kev.json").write_text(json.dumps({"dateReleased": DATE, "count": 1,
                                          "vulnerabilities": [{"cveID": "CVE-0000-0001"}]}))
    feeds.refresh("kev", "kev.json")


def run(probability):
    Path("scores.csv").write_text(
        f"#model_version:demo,score_date:{DATE}\ncve,epss,percentile\n"
        f"CVE-0000-0002,0.35,0.99\nCVE-0000-0003,{probability},0.98\n")
    feeds.refresh("epss", "scores.csv")
    return report.scan(Path("package-lock.json"), project="synthetic-triage")["findings"]


def main():
    print("Limited synthetic demo. All identifiers, evidence and dates are fictional.")
    with tempfile.TemporaryDirectory() as folder, chdir(folder):
        prepare()
        first = run(0.002)
        assert first == run(0.002), "Replay changed the findings"
        second = run(0.34)
        assert [f["package"] for f in first[-2:]] == ["example-a", "example-b"]
        assert [f["package"] for f in second[-2:]] == ["example-b", "example-a"]
        for title, findings in [("First scan and replay agree", first),
                                ("Only B's EPSS changes from 0.2% to 34%", second)]:
            print(f"\n{title}")
            for finding in findings:
                print(f"[{finding['priority']}] {finding['package']}")
                for line in triage.explain(finding):
                    print(line)


if __name__ == "__main__":
    main()
