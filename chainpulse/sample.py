"""Fixed membership for the limited npm demonstration."""

import json
import re
from datetime import datetime
from pathlib import Path

IDS = (
    "GHSA-35jh-r3h4-6jhm",
    "GHSA-p6mc-m468-83gw",
    "GHSA-29mw-wpgm-hmr9",
    "GHSA-hrpp-h998-j3pp",
    "GHSA-566m-qj78-rww5",
)
SOURCE = "https://api.osv.dev/v1/vulns/"
DEMO = Path(__file__).with_name("data") / "npm.json"
TIMESTAMP = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d:\d\d)")


def affected_entries(record):
    """Validate the common OSV shape for both single records and bulk catalogs."""
    affected = record.get("affected", [])
    if not isinstance(affected, list):
        raise TypeError("invalid affected list")
    for item in affected:
        if not isinstance(item, dict) or not isinstance(item.get("package", {}), dict):
            raise TypeError("invalid affected entry")
        yield item.get("package", {}), item


def validate_record(expected: str, record: dict) -> None:
    """Check the fields we consume, retaining the entire source object."""
    if not isinstance(record, dict) or record.get("id") != expected:
        raise ValueError("unexpected advisory ID or response shape")
    for field in ("modified", "published", "withdrawn"):
        if field != "modified" and field not in record:
            continue
        value = record.get(field)
        if not isinstance(value, str) or not TIMESTAMP.fullmatch(value):
            raise ValueError(f"invalid {field} timestamp")
        # Validate the calendar value without rounding the stored source string.
        datetime.fromisoformat(value)

    if not isinstance(record.get("summary", ""), str):
        raise TypeError("invalid summary")
    npm = False
    for package, _ in affected_entries(record):
        if package.get("ecosystem") == "npm" and package.get("name"):
            npm = True
    if not npm and "withdrawn" not in record:
        raise ValueError("no npm package in active record")


def load_demo(path: Path = DEMO) -> dict[str, dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    records = data.get("records") if isinstance(data, dict) else None
    if not isinstance(records, list) or len(records) != len(IDS):
        raise ValueError("expected five bundled records")
    result = {}
    for record in records:
        key = record.get("id") if isinstance(record, dict) else None
        if key not in IDS or key in result:
            raise ValueError("unexpected or duplicate sample ID")
        result[key] = record
    return result
