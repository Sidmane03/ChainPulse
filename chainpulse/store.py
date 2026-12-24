"""Single-writer DuckDB store for one sample mode."""

import json
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import duckdb

from .sample import IDS, load_demo, validate_record

SCHEMA = """
CREATE TABLE IF NOT EXISTS advisories (
    id VARCHAR PRIMARY KEY,
    body VARCHAR NOT NULL,
    collected_at VARCHAR NOT NULL
);
CREATE SEQUENCE IF NOT EXISTS run_id;
CREATE TABLE IF NOT EXISTS runs (
    id BIGINT PRIMARY KEY DEFAULT nextval('run_id'),
    started VARCHAR NOT NULL,
    finished VARCHAR,
    status VARCHAR NOT NULL,
    checked INTEGER, inserted INTEGER, updated INTEGER, unchanged INTEGER,
    failed INTEGER, failed_id VARCHAR, reason VARCHAR
);
"""


def now():
    # ISO UTC strings also work on Windows without a system IANA time zone database.
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def latest(db, *, success=None):
    condition = ""
    if success is not None:
        condition = "WHERE status = 'success'" if success else "WHERE status != 'success'"
    result = db.execute(f"SELECT * FROM runs {condition} ORDER BY id DESC LIMIT 1")
    row = result.fetchone()
    if row:
        return dict(zip([column[0] for column in result.description], row))


def read_record(db, key):
    row = db.execute("SELECT body, collected_at FROM advisories WHERE id = ?", [key]).fetchone()
    if row:
        return json.loads(row[0]), row[1]


def _publish(db, run_id, staged):
    """Called inside a transaction. A successful run is the checkpoint."""
    inserted = updated = 0
    for key, body in staged.items():
        previous = db.execute("SELECT body FROM advisories WHERE id = ?", [key]).fetchone()
        if previous is None:
            db.execute("INSERT INTO advisories VALUES (?, ?, ?)", [key, body, now()])
            inserted += 1
        elif previous[0] != body:
            db.execute("UPDATE advisories SET body = ?, collected_at = ? WHERE id = ?",
                       [body, now(), key])
            updated += 1
    db.execute("""
        UPDATE runs SET status = 'success', finished = ?, checked = ?, inserted = ?,
            updated = ?, unchanged = ?, failed = 0 WHERE id = ?
    """, [now(), len(staged), inserted, updated, len(staged) - inserted - updated, run_id])


def refresh(path: Path, load: Callable[[str], dict] | None = None) -> dict:
    """Read all five inputs before changing the last good sample."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(path)) as db:
        db.execute(SCHEMA)
        # DuckDB has granted this process the writer lock. Any previous writer
        # left a durable attempt but did not commit its publication transaction.
        db.execute("""
            UPDATE runs SET status = 'interrupted', reason = 'Writer stopped before commit',
                inserted = 0, updated = 0
            WHERE status = 'running'
        """)
        created = db.execute(
            "INSERT INTO runs (started, status) VALUES (?, 'running') RETURNING id", [now()]
        ).fetchone()
        if created is None:
            raise duckdb.Error("Database did not return a refresh attempt ID")
        run_id = created[0]
        staged = {}
        key = None
        try:
            if load is None:
                load = load_demo().__getitem__
            for key in IDS:
                record = load(key)
                validate_record(key, record)
                staged[key] = json.dumps(record, sort_keys=True, separators=(",", ":"), allow_nan=False)
            key = None
            db.begin()
            try:
                _publish(db, run_id, staged)
                db.commit()
            except BaseException:
                db.rollback()
                raise
        except (duckdb.Error, OSError, ValueError, TypeError, RuntimeError, KeyboardInterrupt) as exc:
            reason = str(exc) if isinstance(exc, (ValueError, OSError)) else type(exc).__name__
            failed = int(key is not None)
            db.execute("""
                UPDATE runs SET status = 'failed', finished = ?, checked = ?, inserted = 0,
                    updated = 0, unchanged = 0, failed = ?, failed_id = ?, reason = ?
                WHERE id = ? AND status = 'running'
            """, [now(), len(staged) + failed, failed, key, reason[:240], run_id])
        result = latest(db)
        if result is None or result["id"] != run_id:
            raise duckdb.Error("Cannot read back the recorded refresh attempt")
        return result
