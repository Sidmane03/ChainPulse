"""Read resolved npm lockfile entries and evaluate OSV version evidence."""

import re
from urllib.parse import urlsplit

from semver import Version

NAME = re.compile(r"(?:@[\w.~+-]+/)?[\w.~+-]+", re.ASCII)
REGISTRIES = {"registry.npmjs.org", "registry.yarnpkg.com"}


def _dependency(path, item):
    if not isinstance(item, dict) or item.get("link") or not path.startswith("node_modules/"):
        raise ValueError("workspace, link or non-registry entry")
    installed = path.rsplit("node_modules/", 1)[-1]
    name = item.get("name", installed)
    if not isinstance(name, str) or not NAME.fullmatch(name) or not NAME.fullmatch(installed):
        raise ValueError("unsupported package name or path")
    if "resolved" in item:
        url = item["resolved"]
        if not isinstance(url, str):
            raise ValueError("invalid source")
        source = urlsplit(url)
        if source.scheme != "https" or source.hostname not in REGISTRIES:
            raise ValueError("unrecognized registry, local or git source")
    version = item.get("version")
    if not isinstance(version, str) or not Version.is_valid(version):
        raise ValueError("missing or unsupported exact npm version")
    return name, version


def dependencies(lock):
    """Collect all paths for each version without installing or resolving anything."""
    if not isinstance(lock, dict) or lock.get("lockfileVersion") != 3:
        raise ValueError("Expected package-lock.json with lockfileVersion 3")
    packages = lock.get("packages")
    if not isinstance(packages, dict) or "" not in packages:
        raise ValueError("Expected a v3 packages map with a root entry")
    if not isinstance(packages[""], dict):
        raise TypeError("Invalid root package")
    found = {}
    skipped = []
    for path, item in sorted(packages.items()):
        if path == "":
            continue
        try:
            key = _dependency(path, item)
        except ValueError as exc:
            skipped.append({"path": path, "reason": str(exc)})
        else:
            found.setdefault(key, []).append(path)
    return found, skipped


def in_range(version: Version, events: list) -> bool:
    """OSV SEMVER intervals. An introduced 0 precedes even 0.0.0 prereleases."""
    if not isinstance(events, list):
        raise TypeError("invalid events")
    changes = []
    limits = []
    introduced = False
    active = False
    for event in events:
        if not isinstance(event, dict) or len(event) != 1:
            raise ValueError("invalid event")
        kind, raw = next(iter(event.items()))
        if not isinstance(raw, str):
            raise TypeError("invalid boundary")
        if kind == "limit":
            limits.append(raw == "*" or version < Version.parse(raw))
        elif kind in ("introduced", "fixed", "last_affected"):
            if kind == "introduced":
                introduced = True
                if raw == "0":
                    active = True
                    continue
            changes.append((Version.parse(raw), kind))
        else:
            raise ValueError("unknown boundary")
    if not introduced:
        raise ValueError("range lacks introduced event")
    for bound, kind in sorted(changes, key=lambda pair: pair[0]):
        if version < bound:
            break
        if kind == "last_affected" and version == bound:
            continue
        active = kind == "introduced"
    return active and (not limits or any(limits))


def match(version: str, affected: dict):
    """Return the supporting list entry or event sequence, plus any coverage gap."""
    versions = affected.get("versions", [])
    ranges = affected.get("ranges", [])
    if not isinstance(versions, list) or not isinstance(ranges, list):
        return None, "invalid version evidence"
    if version in versions:
        return {"listed": version}, None
    warning = None
    if not versions and not ranges:
        warning = "missing version evidence"
    if any(not isinstance(v, str) for v in versions):
        warning = "malformed version list"
    parsed = Version.parse(version)
    for interval in ranges:
        if not isinstance(interval, dict) or interval.get("type") != "SEMVER":
            warning = "unsupported range type"
            continue
        events = interval.get("events", [])
        try:
            if in_range(parsed, events):
                return {"events": events}, None
        except (TypeError, ValueError):
            warning = "invalid SEMVER events"
    return None, warning
