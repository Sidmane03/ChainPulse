"""Local-only dashboard. Only the scan route writes to project history."""

import json
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import cast
from urllib.parse import parse_qs, urlsplit

import duckdb

from . import history, report, triage

ASSETS = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
          "/style.css": ("style.css", "text/css")}
LIMIT = 16 * 1024 * 1024


def scan_files(payload):
    if not isinstance(payload, dict):
        raise TypeError("Expected a scan request")
    project = payload.get("project")
    if not isinstance(project, str) or not project.strip() or len(project) > 128:
        raise ValueError("Enter a project name of up to 128 characters")
    with tempfile.TemporaryDirectory() as folder:
        paths = {}
        for name in ("package-lock.json", "requirements.txt"):
            if name in payload:
                text = payload[name]
                if not isinstance(text, str):
                    raise ValueError("Expected UTF-8 file contents")
                paths[name] = Path(folder) / name
                paths[name].write_bytes(text.encode("utf-8"))
        return report.scan(paths.get("package-lock.json"), requirements=paths.get("requirements.txt"),
                           project=project.strip(), input_names=True)


class Dashboard(ThreadingHTTPServer):
    def __init__(self, port, demo, sample_first):
        super().__init__(("127.0.0.1", port), Handler)
        self.host = f"127.0.0.1:{self.server_port}"
        self.demo = demo
        self.sample_first = sample_first
        self.lock = threading.Lock()

    def data(self, params):
        projects = history.projects()
        project = params.get("project", [None])[0]
        sample = project is None and ("demo" in params or self.sample_first or not projects)
        if sample:
            rows = self.demo
            project = rows[0]["project_id"]
        else:
            project = project or projects[0]
            rows = history.read(project)
        data = history.timeline(project, rows, params.get("scan", [None])[0])
        return dict(data, demo=sample, projects=projects, priorities=triage.ORDER)


class Handler(BaseHTTPRequestHandler):
    timeout = 15

    @property
    def dashboard(self):
        return cast(Dashboard, self.server)

    def log_request(self, code="-", size="-"):
        # Query strings may include private project names.
        pass

    def send(self, value, status=200, mime="application/json"):
        body = value if isinstance(value, bytes) else json.dumps(value, allow_nan=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'; "
                         "base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)

    def allowed(self):
        host = self.dashboard.host
        if self.headers.get("Host") != host:
            return False
        if self.command == "GET" and self.path == "/":
            return True  # Allow following a link to the public shell. Data remains same-origin.
        return (self.headers.get("Origin", "http://" + host) == "http://" + host and
                self.headers.get("Sec-Fetch-Site", "none") in ("none", "same-origin"))

    def do_GET(self):
        if not self.allowed():
            return self.send({"error": "Use the local dashboard URL"}, 403)
        try:
            url = urlsplit(self.path)
            if url.path in ASSETS:
                name, mime = ASSETS[url.path]
                return self.send((Path(__file__).parent / "web" / name).read_bytes(), mime=mime)
            if url.path == "/data":
                with self.dashboard.lock:
                    data = self.dashboard.data(parse_qs(url.query, keep_blank_values=True))
                return self.send(data)
            self.send({"error": "Unknown route"}, 404)
        except (OSError, duckdb.Error, ValueError, KeyError, TypeError):
            self.send({"error": "Cannot open this report. Check local history and reload."}, 400)

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= LIMIT:
                return self.send({"error": "Request must fit within 16 MiB. Try the CLI."}, 413)
            # Unread request bytes can reset a Windows socket before the client sees a rejection.
            body = self.rfile.read(length)
            if (not self.allowed() or self.headers.get("Origin") != "http://" + self.dashboard.host
                    or self.headers.get_content_type() != "application/json"):
                return self.send({"error": "Use the local scan form"}, 403)
            if self.path != "/scan":
                return self.send({"error": "Unknown route"}, 404)
            payload = json.loads(body)
            with self.dashboard.lock:
                result = scan_files(payload)
            self.send({"project": result["project_id"], "scan": result["scan_id"]})
        except (ValueError, TypeError, RecursionError) as exc:
            self.send({"error": str(exc)[:300]}, 400)
        except (OSError, duckdb.Error):
            self.send({"error": "Cannot save this scan. Check the local database and retry."}, 503)


def serve(port, sample_first):
    from examples.dashboard_demo import build

    with Dashboard(port, build(), sample_first) as server:
        print(f"ChainPulse running at http://{server.host}/  |  Ctrl+C to stop", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
