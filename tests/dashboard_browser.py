"""Run with python -m tests.dashboard_browser and an optional local Playwright Core install."""

import socket
import subprocess
import tempfile
import threading
import time
from contextlib import chdir
from pathlib import Path

import uvicorn

from chainpulse import dashboard, dashboard_demo
from examples.coverage_demo import prepare


def main():
    script = Path(__file__).resolve().with_suffix(".cjs")
    with tempfile.TemporaryDirectory() as work, chdir(work):
        prepare()
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.bind(("127.0.0.1", 0))
        sock.listen(128)
        host = f"127.0.0.1:{sock.getsockname()[1]}"
        app = dashboard.create_app(dashboard_demo.build(), sample_first=True, allowed_hosts={host})
        server = uvicorn.Server(uvicorn.Config(app, log_level="warning", access_log=False))
        worker = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        worker.start()
        try:
            for _ in range(50):
                if server.started:
                    break
                time.sleep(0.05)
            subprocess.run(["node", str(script), f"http://{host}/"], check=True, timeout=100)
        finally:
            server.should_exit = True
            worker.join(timeout=5)
            sock.close()


if __name__ == "__main__":
    main()
