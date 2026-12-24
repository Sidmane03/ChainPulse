"""Read only fixed public OSV records. Never follow advisory links."""

import json

import httpx

from .sample import IDS, SOURCE
from .store import refresh

MAX_BYTES = 2 * 1024 * 1024


def fetch(client: httpx.Client, key: str) -> dict:
    if key not in IDS:
        raise ValueError("ID outside the limited sample")
    try:
        with client.stream("GET", SOURCE + key) as response:
            if response.status_code != 200:
                raise ValueError(f"OSV returned HTTP {response.status_code}")
            body = bytearray()
            for chunk in response.iter_bytes(chunk_size=65536):
                if len(body) + len(chunk) > MAX_BYTES:
                    raise ValueError("OSV record exceeds 2 MiB")
                body.extend(chunk)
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
