"""Local-only dashboard. Only the scan route writes to project history."""

import json
import logging
import threading
from contextlib import suppress
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import cast
from urllib.parse import parse_qs, urlsplit

import duckdb

from . import dashboard_demo, history, report, triage, watchlist

ASSETS = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
          "/style.css": ("style.css", "text/css")}
LIMIT = 16 * 1024 * 1024


def scan_files(payload):
    if not isinstance(payload, dict):
        raise TypeError("Expected a scan request")
    project = payload.get("project")
    if not isinstance(project, str) or not project.strip() or len(project) > 128:
        raise ValueError("Enter a project name of up to 128 characters")
    inputs = {key: payload[name] for key, name in report.FILENAMES.items() if name in payload}
    if not inputs:
        raise ValueError("Choose a package-lock.json or requirements.txt file")
    if not all(isinstance(value, str) for value in inputs.values()):
        raise ValueError("Expected UTF-8 file contents")
    for value in (project, *inputs.values()):
        value.encode("utf-8")  # Reject lone surrogates introduced by JSON escapes.
    return report.scan_inputs(inputs, project.strip())


class Dashboard(ThreadingHTTPServer):
    def __init__(self, port, demo, sample_first):
        super().__init__(("127.0.0.1", port), Handler)
        self.host = f"127.0.0.1:{self.server_port}"
        self.demo = demo
        self.sample_first = sample_first
        self.lock = threading.Lock()

    def data(self, params):
        projects = history.projects()
        project = params.get("project", [None])[0] or None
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

    def log_message(self, format, *args):
        # Even parser errors can contain the full request line and private project name.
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
        if self.headers.get_all("Host") != [host]:
            return False
        if self.command == "GET" and self.path == "/":
            return True  # Allow following a link to the public shell. Data remains same-origin.
        origins = self.headers.get_all("Origin")
        if self.headers.get("Sec-Fetch-Site", "none") not in ("none", "same-origin"):
            return False
        return origins == ["http://" + host] or (self.command == "GET" and origins is None)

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
                    data = self.dashboard.data(parse_qs(url.query, keep_blank_values=True, max_num_fields=8))
                return self.send(data)
            if url.path == "/watchlist":
                params = parse_qs(url.query, keep_blank_values=True, max_num_fields=10)
                first = lambda k, default=None: (params.get(k, [default])[0] or default)
                demo = "demo" in params or self.dashboard.sample_first
                with self.dashboard.lock:
                    result = watchlist.view(
                        demo=demo,
                        category=first("category", "all"),
                        ecosystem=first("ecosystem", "all"),
                        priority=first("priority", "all"),
                        role=first("role", "all"),
                        since=first("since"),
                        q=first("q"),
                        sort=first("sort", "priority"),
                        limit=100,
                    )
                return self.send(result)
            self.send({"error": "Unknown route"}, 404)
        except (OSError, duckdb.Error, ValueError, KeyError, TypeError):
            self.send({"error": "Cannot open this report. Check local history and reload."}, 400)

    def do_POST(self):
        lengths = self.headers.get_all("Content-Length", [])
        if "Transfer-Encoding" in self.headers or len(lengths) != 1 or not lengths[0].isdigit():
            return self.send({"error": "Expected a single Content-Length"}, 400)
        try:
            length = int(lengths[0])
            if not 0 < length <= LIMIT:
                return self.send({"error": "Request must fit within 16 MiB. Try the CLI."}, 413)
            # On Windows unread bytes can reset the socket before the rejection arrives.
            body = self.rfile.read(length)
            if len(body) != length:
                return self.send({"error": "Incomplete request body"}, 400)
            if not self.allowed() or self.headers.get_content_type() != "application/json":
                return self.send({"error": "Use the local scan form"}, 403)
            if self.path != "/scan":
                return self.send({"error": "Unknown route"}, 404)
            payload = json.loads(body.decode("utf-8"), object_pairs_hook=report.unique_keys)
            with self.dashboard.lock:
                result = scan_files(payload)
            self.send({"project": result["project_id"], "scan": result["scan_id"]})
        except UnicodeError:
            self.send({"error": "Expected UTF-8 file contents"}, 400)
        except (ValueError, TypeError, RecursionError) as exc:
            self.send({"error": str(exc)[:300]}, 400)
        except (OSError, duckdb.Error) as exc:
            logging.getLogger(__name__).warning("Dashboard scan failed (%s)", type(exc).__name__)
            self.send({"error": "Cannot save this scan. Check the local database and retry."}, 503)


def serve(port, sample_first):
    with Dashboard(port, dashboard_demo.build(), sample_first) as server:
        print(f"ChainPulse running at http://{server.host}/  |  Ctrl+C to stop", flush=True)
        with suppress(KeyboardInterrupt):
            server.serve_forever()
