"""Show the same fictional timeline as the installed dashboard."""

from chainpulse import history
from chainpulse.dashboard_demo import PROJECT, build


if __name__ == "__main__":
    data = history.timeline(PROJECT, build())
    print("Limited synthetic example. All dates, identifiers and evidence are fictional.")
    for row in data["scans"]:
        print(row["observed_at"], row.get("counts", "Incomplete - skipped for comparison"))
    for key, indexes in data["scans"][-1]["changes"].items():
        print(key, len(indexes))
