"""Build a replaceable npm index. Never extract paths supplied by a ZIP."""

import csv
import json
import tempfile
import zipfile
from pathlib import Path

import duckdb
import httpx

from .store import now

EXPORT = "https://storage.googleapis.com/osv-vulnerabilities/npm/all.zip"
CATALOG = Path(".chainpulse/npm.duckdb")
MAX_ARCHIVE = 512 * 1024 * 1024


def alias_groups(records):
    """Connect explicit aliases transitively, choosing a stable lexical root."""
    parents = {}

    def root(key):
        while key in parents:
            key = parents[key]
        return key

    for key, aliases in records:
        for alias in aliases:
            a, b = root(key), root(alias)
            if a != b:
                parents[max(a, b)] = min(a, b)
    return {key: root(key) for key in parents}


def npm_entries(record):
    for item in record.get("affected", []):
        if not isinstance(item, dict) or not isinstance(item.get("package", {}), dict):
            raise TypeError("Malformed affected entry")
        pkg = item.get("package", {})
        if pkg.get("ecosystem") == "npm":
            if not isinstance(pkg.get("name"), str) or not pkg["name"]:
                raise ValueError("Missing npm package name")
            yield pkg["name"], item


def _stage(archive, folder):
    """Use bulk loading instead of issuing hundreds of thousands of inserts."""
    seen = set()
    links = []
    withdrawn = 0
    with (zipfile.ZipFile(archive) as source,
          (folder / "records.csv").open("w", encoding="utf-8", newline="") as records,
          (folder / "packages.csv").open("w", encoding="utf-8", newline="") as packages):
        write_record = csv.writer(records).writerow
        write_package = csv.writer(packages).writerow
        members = source.infolist()
        if len(members) > 600_000 or sum(m.file_size for m in members) > 2_000_000_000:
            raise ValueError("OSV archive exceeds the supported size")
        for member in members:
            if member.is_dir():
                continue
            if not member.filename.endswith(".json") or member.file_size > 8 * 1024 * 1024:
                raise ValueError("Unexpected or oversized OSV archive member")
            record = json.loads(source.read(member))
            key = record.get("id") if isinstance(record, dict) else None
            if not isinstance(key, str) or not key or key in seen or member.filename != key + ".json":
                raise ValueError("Missing, duplicate or inconsistent advisory ID")
            seen.add(key)
            if record.get("withdrawn"):
                withdrawn += 1
                continue
            names = {name for name, _ in npm_entries(record)}
            if not names:
                raise ValueError(f"No active npm package for {key}")
            aliases = record.get("aliases", [])
            if not isinstance(aliases, list) or not all(isinstance(a, str) and a for a in aliases):
                raise ValueError("Invalid OSV aliases")
            if aliases:
                links.append((key, aliases))
            write_record((key, json.dumps(record, separators=(",", ":"), allow_nan=False)))
            for name in names:
                write_package((name, key))
    if not seen:
        raise ValueError("Empty OSV archive")
    with (folder / "groups.csv").open("w", encoding="utf-8", newline="") as groups:
        csv.writer(groups).writerows(alias_groups(links).items())
    return len(seen) - withdrawn, withdrawn


def _build(archive, folder, source, etag):
    if archive.stat().st_size > MAX_ARCHIVE:
        raise ValueError("OSV archive exceeds 512 MiB")
    try:
        active, withdrawn = _stage(archive, folder)
    except (zipfile.BadZipFile, NotImplementedError, RuntimeError, TypeError, RecursionError) as exc:
        raise ValueError("Invalid OSV npm archive") from exc
    meta = {"source": source, "etag": etag, "collected": now(),
            "active": active, "withdrawn": withdrawn}
    with duckdb.connect(str(folder / "catalog.duckdb")) as db:
        db.execute("SET threads=2")
        db.execute("CREATE TABLE snapshot (metadata VARCHAR)")
        db.execute("INSERT INTO snapshot VALUES (?)", [json.dumps(meta)])
        for table, columns in (("records", "id VARCHAR, body VARCHAR"),
                               ("packages", "name VARCHAR, id VARCHAR"),
                               ("groups_map", "id VARCHAR, canonical VARCHAR")):
            db.execute(f"CREATE TABLE {table} ({columns})")
            file = folder / (table.split("_")[0] + ".csv")
            if file.stat().st_size:
                db.execute(f"COPY {table} FROM ? (FORMAT CSV, HEADER FALSE, AUTO_DETECT FALSE, "
                           "MAX_LINE_SIZE 16777216)", [str(file)])
        db.execute("CREATE INDEX by_package ON packages(name)")
    return meta


def metadata(db):
    row = db.execute("SELECT metadata FROM snapshot").fetchone()
    if not row:
        raise ValueError("Missing snapshot metadata")
    return json.loads(row[0])


def refresh_catalog(archive=None, *, path=CATALOG, transport=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as temp:
        folder = Path(temp)
        if archive is not None:
            meta = _build(Path(archive), folder, "local archive", None)
        else:
            previous = {}
            if path.exists():
                with duckdb.connect(str(path), read_only=True) as db:
                    previous = metadata(db)
            headers = {"If-None-Match": previous["etag"]} if previous.get("etag") else {}
            download = folder / "npm.zip"
            try:
                with (httpx.Client(timeout=30, transport=transport) as client,
                      client.stream("GET", EXPORT, headers=headers) as response):
                    if response.status_code == 304 and headers:
                        return previous | {"unchanged": True}
                    if response.status_code != 200:
                        raise ValueError(f"OSV export returned HTTP {response.status_code}")
                    with download.open("wb") as output:
                        for block in response.iter_bytes(65536):
                            if output.tell() + len(block) > MAX_ARCHIVE:
                                raise ValueError("OSV download exceeds 512 MiB")
                            output.write(block)
                    etag = response.headers.get("etag")
            except httpx.HTTPError as exc:
                raise ValueError(f"OSV download failed ({type(exc).__name__})") from exc
            meta = _build(download, folder, EXPORT, etag)
        (folder / "catalog.duckdb").replace(path)
        return meta


def lookup(db, names):
    """Return only requested package evidence, grouped across the full catalog."""
    if not names:
        return
    result = db.execute("""
        SELECT DISTINCT coalesce(g.canonical, r.id), r.body
        FROM packages p JOIN records r USING (id)
        LEFT JOIN groups_map g USING (id)
        WHERE p.name IN (SELECT unnest(?::VARCHAR[]))
    """, [sorted(names)])
    for group, body in result.fetchall():
        yield group, json.loads(body)
