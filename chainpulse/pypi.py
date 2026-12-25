"""Read only literal Python pins. Never resolve, install or follow includes."""

import re

from packaging.utils import InvalidName, canonicalize_name
from packaging.version import Version

from . import versions

PIN = re.compile(r"([A-Za-z0-9._-]+)\s*==\s*([^\s=;#]+)")


def dependencies(text: str):
    found = {}
    skipped = []
    continued = False
    for number, raw in enumerate(text.splitlines(), 1):
        location = f"line {number}"
        line = re.sub(r"(^|\s)#.*", "", raw).strip()
        previous = continued
        continued = line.endswith("\\")
        if previous or continued:
            reason = "multiline requirements are unsupported"
        elif not line:
            continue
        elif (pin := PIN.fullmatch(line)) is None:
            reason = "expected a plain exact name==version pin"
        else:
            name, version = pin.groups()
            try:
                normalized = canonicalize_name(name, validate=True)
                Version(version)
            except InvalidName:
                reason = "invalid PyPI name"
            except ValueError:
                reason = "invalid or non-exact Python version"
            else:
                found.setdefault((normalized, version), []).append(location)
                continue
        skipped.append({"path": location, "reason": reason})
    return found, skipped


def match(version: str, affected: dict):
    return versions.match(version, affected, range_type="ECOSYSTEM", parse=Version)
