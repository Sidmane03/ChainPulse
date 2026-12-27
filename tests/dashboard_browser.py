"""Run with python -m tests.dashboard_browser and an optional local Playwright Core install."""

import subprocess
import tempfile
import threading
from contextlib import chdir
from pathlib import Path

from chainpulse import dashboard, dashboard_demo
from examples.coverage_demo import prepare


def main():
    script = Path(__file__).resolve().with_suffix(".cjs")
    with tempfile.TemporaryDirectory() as work, chdir(work):
        prepare()
        with dashboard.Dashboard(0, dashboard_demo.build(), True) as server:
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                subprocess.run(["node", str(script), f"http://{server.host}/"], check=True, timeout=100)
            finally:
                server.shutdown()
                worker.join()


if __name__ == "__main__":
    main()
