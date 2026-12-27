"""OSV event ordering shared by npm SemVer and PyPI PEP 440."""

from itertools import pairwise


def _boundaries(events, parse):
    """Separate open starts and upper limits from sortable version changes."""
    if not isinstance(events, list):
        raise TypeError("invalid events")
    changes = []
    limits = []
    open_start = False
    for event in events:
        if not isinstance(event, dict) or len(event) != 1:
            raise ValueError("invalid event")
        kind, raw = next(iter(event.items()))
        if not isinstance(raw, str):
            raise TypeError("invalid boundary")
        if kind == "limit":
            limits.append(None if raw == "*" else parse(raw))
        elif kind == "introduced" and raw == "0":
            open_start = True
        elif kind in ("introduced", "fixed", "last_affected"):
            changes.append((parse(raw), kind))
        else:
            raise ValueError("unknown boundary")
    return open_start, changes, limits


def in_range(version, events: list, parse) -> bool:
    """An introduced 0 precedes even the earliest prerelease."""
    active, changes, limits = _boundaries(events, parse)
    changes.sort(key=lambda pair: pair[0])
    if not active and (not changes or changes[0][1] != "introduced"):
        raise ValueError("range must begin with an introduction")
    for (left, kind), (right, other) in pairwise(changes):
        if left == right and kind != other:
            raise ValueError("ambiguous interval boundary")
    for bound, kind in changes:
        if version < bound or (version == bound and kind == "last_affected"):
            break
        active = kind == "introduced"
    return active and (not limits or any(limit is None or version < limit for limit in limits))


def _listed(versions, version, parse, equivalent):
    """npm requires identical text. PyPI also accepts equivalent PEP 440 versions."""
    warning = None
    for listed in versions:
        if not isinstance(listed, str):
            warning = "malformed version list"
            continue
        try:
            candidate = parse(listed)
            if listed == version or candidate == equivalent:
                return {"listed": listed}, None
        except ValueError:
            warning = "invalid listed version"
    return {}, warning


def match(version, affected, *, range_type, parse):
    """An explicit match is sufficient. Otherwise surface unresolved evidence."""
    versions = affected.get("versions", [])
    ranges = affected.get("ranges", [])
    if not isinstance(versions, list) or not isinstance(ranges, list):
        return None, "invalid version evidence"
    if not versions and not ranges:
        return None, "missing version evidence"
    parsed = parse(version)
    evidence, warning = _listed(versions, version, parse, parsed if range_type == "ECOSYSTEM" else None)
    for interval in ranges:
        if not isinstance(interval, dict) or interval.get("type") != range_type:
            if isinstance(interval, dict) and interval.get("type") == "GIT":
                warning = "unsupported range type GIT (a version pin cannot establish the commit)"
            else:
                warning = "unsupported range type"
            continue
        events = interval.get("events", [])
        try:
            if in_range(parsed, events, parse):
                return {**evidence, "events": events}, None
        except (TypeError, ValueError):
            warning = f"invalid or ambiguous {range_type} events"
    return (evidence, None) if evidence else (None, warning)
