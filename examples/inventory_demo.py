"""Build a disposable inventory and reproduce a throttled refresh without a network."""

import sys
import tempfile
from contextlib import chdir
from pathlib import Path

import httpx

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from chainpulse import inventory, mcp_seeds
from chainpulse.__main__ import inventory_status


def throttled(_):
    def respond(request):
        return httpx.Response(429, headers={"Retry-After": "30"})

    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        inventory.download(client, mcp_seeds.ENDPOINTS["reference"])


def main():
    with tempfile.TemporaryDirectory() as folder, chdir(folder):
        path = inventory.store_path(demo=True)
        runs = mcp_seeds.refresh(offline=True)
        assert all(run["status"] == "success" for run in runs)
        before = inventory.summary(path)
        project = inventory.show(path, "demo.example/notes")
        assert len(project["listings"]) == 4
        print("Synthetic example | four sources share the notes project.")
        print("Simulating a GitHub rate limit on the next reference refresh.")
        inventory.collect(path, "reference", throttled)
        after = inventory.summary(path)
        assert before["sources"] == after["sources"]
        assert before["checkpoints"] == after["checkpoints"]
        inventory_status(after, demo=True)
        print(f"Deduplication | {after['listings']} listings, {after['projects']} projects. "
              "The previous reference listings are still available.")


if __name__ == "__main__":
    main()
