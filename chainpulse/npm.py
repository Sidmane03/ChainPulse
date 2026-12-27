"""Read resolved npm lockfile entries and evaluate OSV version evidence."""

import re
from urllib.parse import urlsplit

from semver import Version

from . import versions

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
        try:
            source = urlsplit(url)
            port = source.port
        except ValueError:
            raise ValueError("invalid registry URL") from None
        if source.scheme != "https" or source.hostname not in REGISTRIES or port not in (None, 443):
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


def match(version: str, affected: dict):
    return versions.match(version, affected, range_type="SEMVER", parse=Version.parse)
