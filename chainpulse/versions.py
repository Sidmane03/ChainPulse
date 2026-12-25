"""OSV event ordering shared by npm SemVer and PyPI PEP 440."""

from itertools import pairwise


def in_range(version, events: list, parse) -> bool:
    """An introduced 0 precedes even the earliest prerelease."""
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
            limits.append(raw == "*" or version < parse(raw))
        elif kind in ("introduced", "fixed", "last_affected"):
            if kind == "introduced":
                introduced = True
                if raw == "0":
                    active = True
                    continue
            changes.append((parse(raw), kind))
        else:
            raise ValueError("unknown boundary")
    if not introduced:
        raise ValueError("range lacks introduced event")
    changes.sort(key=lambda pair: pair[0])
    if not active and changes[0][1] != "introduced":
        raise ValueError("closing boundary before introduction")
    for (left, kind), (right, other) in pairwise(changes):
        if left == right and kind != other:
            raise ValueError("ambiguous interval boundary")
    for bound, kind in changes:
        if version < bound:
            break
        if kind == "last_affected" and version == bound:
            continue
        active = kind == "introduced"
    return active and (not limits or any(limits))


def match(version, affected, *, range_type, parse):
    """An explicit match is sufficient. Otherwise surface unresolved evidence."""
    versions = affected.get("versions", [])
    ranges = affected.get("ranges", [])
    if not isinstance(versions, list) or not isinstance(ranges, list):
        return None, "invalid version evidence"
    warning = None if versions or ranges else "missing version evidence"
    parsed = parse(version)
    evidence = {}
    for listed in versions:
        if not isinstance(listed, str):
            warning = "malformed version list"
            continue
        try:
            candidate = parse(listed)
            if listed == version or (range_type == "ECOSYSTEM" and parsed == candidate):
                evidence["listed"] = listed
                break
        except ValueError:
            warning = "invalid listed version"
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
