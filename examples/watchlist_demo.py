"""Reproducible offline demo of the dependency-first MCP & AI-agent watchlist."""

import tempfile
from pathlib import Path
from unittest.mock import patch

import httpx

from chainpulse import watchlist


def main():
    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "watchlist-demo.duckdb"
        meta = watchlist.refresh(offline=True, path=db)
        print("Watchlist offline demo | packages=", meta["counts"]["packages"],
              "findings=", meta["counts"]["findings"])
        print("By priority:", meta["counts"]["by_priority"])
        print("By category:", meta["counts"]["by_category"])

        print("\nTop shared dependencies:")
        for pkg in watchlist.list_packages(db, limit=5):
            print(f"  {pkg['ecosystem']} {pkg['package']} | role={pkg['role']} "
                  f"| used_by={pkg['dependent_count']} | advisories={pkg['advisory_count']}")

        print("\nMCP findings (sorted by priority):")
        for item in watchlist.list_findings(db, category="mcp"):
            print(f"  [{item['priority']}] {item['ecosystem']} {item['package']} | "
                  f"{item['group_id']} | published={item['published_at']}")

        # Demonstrate atomic preservation when a live registry returns HTTP 429.
        def throttled(_request):
            return httpx.Response(429, headers={"Retry-After": "30"})

        with patch.object(watchlist, "_match_catalog", return_value=({"collected": None, "checked": None, "warnings": []}, [])):
            updated = watchlist.refresh(
                offline=False,
                fetch_downloads=False,
                include_inventory=False,
                transport=httpx.MockTransport(throttled),
                path=db,
            )
        print("\nAfter simulated HTTP 429 refresh:")
        print(f"  warnings={len(updated['warnings'])} sample={updated['warnings'][0]}")
        print(f"  anchors_retained={updated['counts']['by_role'].get('anchor', 0)}")


if __name__ == "__main__":
    main()
