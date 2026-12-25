"""Build independent OSV indexes. Never extract paths supplied by a ZIP."""

import csv
import json
import tempfile
import zipfile
from pathlib import Path

import duckdb
import httpx
from packaging.utils import canonicalize_name

from .store import now

EXPORT = "https://storage.googleapis.com/osv-vulnerabilities/npm/all.zip"
CATALOG = Path(".chainpulse/npm.duckdb")
CATALOGS = {"npm": CATALOG, "PyPI": Path(".chainpulse/pypi.duckdb")}
EXPORTS = {"npm": EXPORT, "PyPI": "https://storage.googleapis.com/osv-vulnerabilities/PyPI/all.zip"}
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


def entries(record, ecosystem):
    for item in record.get("affected", []):
        if not isinstance(item, dict) or not isinstance(item.get("package", {}), dict):
            raise TypeError("Malformed affected entry")
        pkg = item.get("package", {})
        if pkg.get("ecosystem") == ecosystem:
            if not isinstance(pkg.get("name"), str) or not pkg["name"]:
                raise ValueError(f"Missing {ecosystem} package name")
            name = pkg["name"]
            yield canonicalize_name(name) if ecosystem == "PyPI" else name, item


def npm_entries(record):
    return entries(record, "npm")


def _stage(archive, folder, ecosystem):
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
            names = {name for name, _ in entries(record, ecosystem)}
            if not names:
                raise ValueError(f"No active {ecosystem} package for {key}")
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


def _build(archive, folder, source, etag, ecosystem):
    if archive.stat().st_size > MAX_ARCHIVE:
        raise ValueError("OSV archive exceeds 512 MiB")
    try:
        active, withdrawn = _stage(archive, folder, ecosystem)
    except (zipfile.BadZipFile, NotImplementedError, RuntimeError, TypeError, RecursionError) as exc:
        raise ValueError(f"Invalid OSV {ecosystem} archive") from exc
    collected = now()
    meta = {"source": source, "etag": etag, "collected": collected, "checked": collected,
            "ecosystem": ecosystem,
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
    meta = json.loads(row[0])
    if not isinstance(meta, dict) or not isinstance(meta.get("collected"), str):
        raise TypeError("Invalid snapshot metadata")
    return meta


def refresh_catalog(archive=None, *, ecosystem="npm", path=None, transport=None):
    path = path or CATALOGS[ecosystem]
    path.parent.mkdir(parents=True, exist_ok=True)
    marker = path.with_suffix(".pending")
    marker.write_text(now(), encoding="ascii")
    result = _refresh(archive, ecosystem, path, transport)
    marker.unlink()
    return result


def _refresh(archive, ecosystem, path, transport):
    url = EXPORTS[ecosystem]
    with tempfile.TemporaryDirectory(dir=path.parent) as temp:
        folder = Path(temp)
        if archive is not None:
            meta = _build(Path(archive), folder, "local archive", None, ecosystem)
        else:
            previous = {}
            if path.exists():
                try:
                    with duckdb.connect(str(path), read_only=True) as db:
                        previous = metadata(db)
                except (duckdb.Error, ValueError, TypeError):
                    # No reliable ETag. Replace only after validating a full download.
                    previous = {}
            headers = {}
            if previous.get("source") == url and previous.get("etag"):
                headers["If-None-Match"] = previous["etag"]
            download = folder / "all.zip"
            try:
                with (httpx.Client(timeout=30, transport=transport) as client,
                      client.stream("GET", url, headers=headers) as response):
                    if response.status_code == 304 and headers:
                        previous["checked"] = now()
                        with duckdb.connect(str(path)) as db:
                            db.execute("UPDATE snapshot SET metadata = ?", [json.dumps(previous)])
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
            meta = _build(download, folder, url, etag, ecosystem)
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
