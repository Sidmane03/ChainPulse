"""Bound public downloads and fetch the five live sample advisories."""

import json

import httpx

from .sample import IDS, SOURCE
from .store import refresh

MAX_BYTES = 2 * 1024 * 1024


class SourceError(ValueError):
    """A locally generated diagnostic safe to include in refresh history."""


def bounded_chunks(response, limit, message):
    """Count decoded bytes, including when the server omits Content-Length."""
    for chunk in response.iter_bytes(65536):
        limit -= len(chunk)
        if limit < 0:
            raise SourceError(message)
        yield chunk


def fetch(client: httpx.Client, key: str) -> dict:
    if key not in IDS:
        raise ValueError("ID outside the limited sample")
    try:
        with client.stream("GET", SOURCE + key) as response:
            if response.status_code != 200:
                raise ValueError(f"OSV returned HTTP {response.status_code}")
            body = b"".join(bounded_chunks(response, MAX_BYTES, "OSV record exceeds 2 MiB"))
    except httpx.TimeoutException as exc:
        raise ValueError("OSV request timed out") from exc
    except httpx.HTTPError as exc:
        raise ValueError(f"OSV request failed ({type(exc).__name__})") from exc
    try:
        return json.loads(body)
    except (ValueError, RecursionError) as exc:
        raise ValueError("OSV returned invalid JSON") from exc


def refresh_live(path, *, transport=None):
    with httpx.Client(timeout=10.0, follow_redirects=False, transport=transport) as client:
        return refresh(path, lambda key: fetch(client, key))
