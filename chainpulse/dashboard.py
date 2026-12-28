"""Local-first and ASGI-ready FastAPI dashboard. Only POST /scan writes to project history."""

import json
import logging
import os
import socket
import threading
from contextlib import suppress
from pathlib import Path

import duckdb
import uvicorn
from fastapi import FastAPI, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from starlette.concurrency import run_in_threadpool

from . import dashboard_demo, history, report, triage, watchlist

WEB_DIR = Path(__file__).parent / "web"
ASSETS = {
    "/": ("index.html", "text/html"),
    "/app.js": ("app.js", "text/javascript"),
    "/style.css": ("style.css", "text/css"),
}
LIMIT = 16 * 1024 * 1024
SECURITY_HEADERS = {
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Content-Security-Policy": (
        "default-src 'self'; img-src 'self' data:; object-src 'none'; "
        "frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
    ),
}
logger = logging.getLogger(__name__)


def _env_list(name):
    raw = os.getenv(name, "")
    return [item.strip() for item in raw.split(",") if item.strip()]


def _json(value, status=200):
    body = json.dumps(value, allow_nan=False).encode("utf-8")
    return Response(content=body, status_code=status, media_type="application/json; charset=utf-8")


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


def _is_allowed(request: Request, *, allowed_hosts, allowed_origins):
    hosts = request.headers.getlist("host")
    if len(hosts) != 1:
        return False
    host = hosts[0]
    if allowed_hosts is not None:
        if host not in allowed_hosts and host.split(":", 1)[0] not in allowed_hosts:
            return False
    if request.method == "GET" and request.url.path in ("/", "/health"):
        return True
    origins = request.headers.getlist("origin")
    if request.headers.get("sec-fetch-site", "none") not in ("none", "same-origin"):
        return False
    if allowed_origins is not None:
        if origins:
            return len(origins) == 1 and origins[0] in allowed_origins
        return request.method == "GET"
    expected_origin = f"http://{host}"
    return origins == [expected_origin] or (request.method == "GET" and not origins)


def _timeline_data(demo_rows, sample_first, project, scan):
    projects = history.projects()
    target = project or None
    use_demo = target is None and (sample_first or not projects)
    if use_demo:
        rows = demo_rows
        target = rows[0]["project_id"]
    else:
        target = target or projects[0]
        rows = history.read(target)
    data = history.timeline(target, rows, scan)
    return dict(data, demo=use_demo, projects=projects, priorities=triage.ORDER)


def create_app(
    demo=None,
    *,
    sample_first=None,
    allowed_hosts=None,
    allowed_origins=None,
    disable_scans=None,
):
    demo_rows = demo if demo is not None else dashboard_demo.build()
    sample_mode = bool(sample_first if sample_first is not None else os.getenv("CHAINPULSE_SAMPLE_FIRST") == "1")
    read_only = bool(disable_scans if disable_scans is not None else os.getenv("CHAINPULSE_DISABLE_SCANS") == "1")
    env_hosts = _env_list("CHAINPULSE_ALLOWED_HOSTS")
    env_origins = _env_list("CHAINPULSE_ALLOWED_ORIGINS")
    hosts = set(allowed_hosts) if allowed_hosts is not None else (set(env_hosts) if env_hosts else None)
    origins = set(allowed_origins) if allowed_origins is not None else (set(env_origins) if env_origins else None)
    docs_enabled = os.getenv("CHAINPULSE_DOCS") == "1"
    lock = threading.Lock()

    app = FastAPI(
        title="ChainPulse",
        docs_url="/docs" if docs_enabled else None,
        redoc_url=None,
        openapi_url="/openapi.json" if docs_enabled else None,
    )
    app.state.allowed_hosts = hosts
    app.state.allowed_origins = origins
    app.state.lock = lock

    if origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=sorted(origins),
            allow_methods=["GET", "POST"],
            allow_headers=["Content-Type"],
        )

    @app.middleware("http")
    async def security_middleware(request: Request, call_next):
        response = await call_next(request)
        for header, value in SECURITY_HEADERS.items():
            response.headers[header] = value
        return response

    @app.get("/health")
    def health():
        return {"status": "ok"}

    def _serve_asset(name, mime):
        return Response(
            content=(WEB_DIR / name).read_bytes(),
            media_type=f"{mime}; charset=utf-8",
        )

    for route_path, (filename, mime) in ASSETS.items():
        app.add_api_route(
            route_path,
            lambda n=filename, m=mime: _serve_asset(n, m),
            methods=["GET"],
            include_in_schema=False,
        )

    @app.middleware("http")
    async def origin_guard(request: Request, call_next):
        # Allow preflight when CORS origins are explicitly configured.
        if request.method == "OPTIONS" and app.state.allowed_origins:
            return await call_next(request)
        if request.method == "POST":
            lengths = request.headers.getlist("content-length")
            if "transfer-encoding" in request.headers or len(lengths) != 1 or not lengths[0].isdigit():
                return _json({"error": "Expected a single Content-Length"}, 400)
            length = int(lengths[0])
            if not 0 < length <= LIMIT:
                return _json({"error": "Request must fit within 16 MiB. Try the CLI."}, 413)
            body = await request.body()
            if len(body) != length:
                return _json({"error": "Incomplete request body"}, 400)
            if (
                not _is_allowed(request, allowed_hosts=app.state.allowed_hosts, allowed_origins=app.state.allowed_origins)
                or request.headers.get("content-type", "").split(";", 1)[0].strip().lower() != "application/json"
            ):
                return _json({"error": "Use the local scan form"}, 403)
        elif not _is_allowed(request, allowed_hosts=app.state.allowed_hosts, allowed_origins=app.state.allowed_origins):
            return _json({"error": "Use the local dashboard URL"}, 403)
        return await call_next(request)

    @app.get("/data")
    def get_data(
        request: Request,
        project: str | None = Query(default=None),
        scan: str | None = Query(default=None),
    ):
        try:
            force_demo = "demo" in request.query_params and not project
            with lock:
                payload = _timeline_data(demo_rows, sample_mode or force_demo, project, scan)
            return _json(payload)
        except (OSError, duckdb.Error, ValueError, KeyError, TypeError):
            return _json({"error": "Cannot open this report. Check local history and reload."}, 400)

    @app.get("/watchlist")
    def get_watchlist(
        request: Request,
        category: str = Query(default="all"),
        ecosystem: str = Query(default="all"),
        priority: str = Query(default="all"),
        role: str = Query(default="all"),
        since: str | None = Query(default=None),
        q: str | None = Query(default=None),
        sort: str = Query(default="priority"),
        limit: int = Query(default=100, ge=1, le=200),
    ):
        try:
            demo_flag = "demo" in request.query_params or sample_mode
            with lock:
                result = watchlist.view(
                    demo=demo_flag,
                    category=category or "all",
                    ecosystem=ecosystem or "all",
                    priority=priority or "all",
                    role=role or "all",
                    since=since or None,
                    q=q or None,
                    sort=sort or "priority",
                    limit=limit,
                )
            return _json(result)
        except (OSError, duckdb.Error, ValueError, KeyError, TypeError):
            return _json({"error": "Cannot open this report. Check local history and reload."}, 400)

    @app.post("/scan")
    async def post_scan(request: Request):
        if read_only:
            return _json({"error": "Scanning is disabled on this read-only instance."}, 403)
        def _run_scan(payload):
            with lock:
                return scan_files(payload)

        try:
            raw = await request.body()
            payload = json.loads(raw.decode("utf-8"), object_pairs_hook=report.unique_keys)
            result = await run_in_threadpool(_run_scan, payload)
            return _json({"project": result["project_id"], "scan": result["scan_id"]})
        except UnicodeError:
            return _json({"error": "Expected UTF-8 file contents"}, 400)
        except (ValueError, TypeError, RecursionError) as exc:
            return _json({"error": str(exc)[:300]}, 400)
        except (OSError, duckdb.Error) as exc:
            logger.warning("Dashboard scan failed (%s)", type(exc).__name__)
            return _json({"error": "Cannot save this scan. Check the local database and retry."}, 503)

    @app.exception_handler(404)
    async def not_found(_request: Request, _exc):
        return JSONResponse({"error": "Unknown route"}, status_code=404)

    return app


# Module-level ASGI entry point for hosted deployments:
#   uvicorn chainpulse.dashboard:app --host 0.0.0.0 --port 8000
app = create_app()


def serve(port, sample_first):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", port))
    sock.listen(128)
    actual_port = sock.getsockname()[1]
    host = f"127.0.0.1:{actual_port}"
    local_app = create_app(
        dashboard_demo.build(),
        sample_first=sample_first,
        allowed_hosts={host},
    )
    config = uvicorn.Config(local_app, log_level="warning", access_log=False, server_header=False)
    server = uvicorn.Server(config)
    print(f"ChainPulse running at http://{host}/  |  Ctrl+C to stop", flush=True)
    try:
        with suppress(KeyboardInterrupt):
            server.run(sockets=[sock])
    finally:
        sock.close()
