"""Independent bulk intelligence snapshots. Scans only read local data."""

import csv
import gzip
import json
import re
import tempfile
import zlib
from datetime import UTC, datetime, timedelta
from io import BytesIO
from pathlib import Path

import duckdb
import httpx

from .store import now

ROOT = Path(".chainpulse")
URLS = {
    "kev": "https://raw.githubusercontent.com/cisagov/kev-data/main/known_exploited_vulnerabilities.json",
    "epss": "https://epss.empiricalsecurity.com/epss_scores-current.csv.gz",
}
CVE = re.compile(r"CVE-[0-9]{4}-[0-9]{4,}")
LIMIT = 32 * 1024 * 1024


def _download(feed, path, transport):
    url = httpx.URL(URLS[feed])
    with httpx.Client(timeout=30, transport=transport) as client:
        for _ in range(3):
            with client.stream("GET", url) as response:
                if response.next_request is not None:
                    target = response.next_request.url
                    if target.scheme != "https" or target.host != url.host or target.port != url.port:
                        raise ValueError("Unexpected feed redirect")
                    url = target
                    continue
                if response.status_code != 200:
                    raise ValueError(f"Feed returned HTTP {response.status_code}")
                with path.open("wb") as dest:
                    for block in response.iter_bytes(65536):
                        if dest.tell() + len(block) > LIMIT:
                            raise ValueError("Feed exceeds 32 MiB")
                        dest.write(block)
                return
    raise ValueError("Too many feed redirects")


def _kev(data, write):
    doc = json.loads(data)
    if not isinstance(doc, dict) or not isinstance(doc.get("vulnerabilities"), list):
        raise TypeError("Missing KEV entries")
    entries = doc["vulnerabilities"]
    if type(doc.get("count")) is not int or doc["count"] != len(entries):
        raise ValueError("KEV count mismatch")
    for entry in entries:
        if not isinstance(entry, dict):
            raise TypeError("Invalid KEV entry")
        write(entry.get("cveID"), 1)
    return {"date": doc.get("dateReleased")}


def _epss(data, write):
    lines = data.decode("utf-8-sig").splitlines()
    if not lines or not lines[0].startswith("#"):
        raise ValueError("Missing EPSS metadata")
    fields = dict(field.split(":", 1) for field in lines[0][1:].split(","))
    reader = csv.reader(lines[1:], strict=True)
    if next(reader, None) != ["cve", "epss", "percentile"]:
        raise ValueError("Invalid EPSS columns")
    for cve, probability, percentile in reader:
        score = float(probability)
        if not 0 <= score <= 1 or not 0 <= float(percentile) <= 1:
            raise ValueError("Invalid EPSS probability or percentile")
        write(cve, score)
    return {"date": fields.get("score_date"), "model": fields.get("model_version")}


def _build(feed, source, folder, origin):
    with source.open("rb") as file:
        data = file.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("Feed exceeds 32 MiB")
    if feed == "epss" and data.startswith(b"\x1f\x8b"):
        with gzip.GzipFile(fileobj=BytesIO(data)) as archive:
            data = archive.read(LIMIT + 1)
        if len(data) > LIMIT:
            raise ValueError("Expanded EPSS exceeds 32 MiB")
    rows = folder / "rows.csv"
    with rows.open("w", encoding="ascii", newline="") as output:
        writer = csv.writer(output)

        def write(cve, value):
            if not isinstance(cve, str) or not CVE.fullmatch(cve):
                raise ValueError("Invalid CVE identifier")
            writer.writerow((cve, value))

        meta = (_kev if feed == "kev" else _epss)(data, write)
    if not rows.stat().st_size:
        raise ValueError("Empty feed")
    if not isinstance(meta["date"], str) or not datetime.fromisoformat(meta["date"]).tzinfo:
        raise ValueError("Missing or invalid feed timestamp")
    with duckdb.connect(str(folder / "new.duckdb")) as db:
        db.execute("CREATE TABLE scores (cve VARCHAR PRIMARY KEY, value DOUBLE NOT NULL)")
        db.execute("COPY scores FROM ? (FORMAT CSV, HEADER FALSE, AUTO_DETECT FALSE)", [str(rows)])
        count, = db.execute("SELECT count(*) FROM scores").fetchall()[0]
        meta.update(source=origin, collected=now(), count=count)
        db.execute("CREATE TABLE snapshot (metadata VARCHAR)")
        db.execute("INSERT INTO snapshot VALUES (?)", [json.dumps(meta)])
    return meta


def refresh(feed, file=None, *, transport=None):
    """A marker survives failed or interrupted publication, even on a first run."""
    url = URLS[feed]
    ROOT.mkdir(exist_ok=True)
    marker = ROOT / f"{feed}.pending"
    marker.write_text(now(), encoding="ascii")
    with tempfile.TemporaryDirectory(dir=ROOT) as temp:
        folder = Path(temp)
        try:
            if file is None:
                file = folder / "download"
                _download(feed, file, transport)
                origin = url
            else:
                origin = "local file"
            meta = _build(feed, Path(file), folder, origin)
        except (httpx.HTTPError, csv.Error, zlib.error, EOFError, RecursionError) as exc:
            raise ValueError(f"Feed read failed ({type(exc).__name__})") from exc
        (folder / "new.duckdb").replace(ROOT / f"{feed}.duckdb")
    marker.unlink()
    return meta


def lookup(feed, cves, *, demo=False):
    """Return metadata and only the requested CVEs. Missing KEV rows need a valid snapshot."""
    path = ROOT / f"{feed}.duckdb"
    warnings = []
    missing = {"date": None, "collected": None, "source": URLS[feed], "warnings": warnings}
    if demo:
        warnings.append("Limited demo excludes live feeds")
        return missing, {}
    if (ROOT / f"{feed}.pending").exists():
        warnings.append("Latest refresh failed or is unfinished")
    if not path.exists():
        warnings.append(f"No snapshot. Run {feed}-refresh")
        return missing, {}
    try:
        with duckdb.connect(str(path), read_only=True) as db:
            row = db.execute("SELECT metadata FROM snapshot").fetchone()
            if not row:
                raise ValueError("Missing snapshot metadata")
            meta = json.loads(row[0])
            for field in ("date", "collected"):
                if not datetime.fromisoformat(meta[field]).tzinfo:
                    raise ValueError("Invalid timestamp")
            values = dict(db.execute(
                "SELECT cve, value FROM scores WHERE cve IN (SELECT unnest(?::VARCHAR[]))",
                [sorted(cves)]).fetchall())
        # KEV releases may be irregular. EPSS is daily, so check its score date too.
        stamp = meta["date"] if feed == "epss" else meta["collected"]
        if datetime.now(UTC) - datetime.fromisoformat(stamp) > timedelta(days=2):
            warnings.append(f"Stale snapshot. Run {feed}-refresh")
    except (duckdb.Error, OSError, KeyError, TypeError, ValueError):
        warnings.append(f"Unreadable snapshot. Run {feed}-refresh")
        return missing, {}
    return meta | {"warnings": warnings}, values
