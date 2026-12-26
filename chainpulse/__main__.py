"""Inspect local npm and PyPI dependencies and maintain a public MCP server inventory."""

import argparse
import json
import sys
from pathlib import Path
from unicodedata import category

import duckdb

from .sample import IDS, SOURCE
from .store import latest, read_record, refresh


def clean(value):
    """Keep source text printable on one terminal line."""
    return "".join(c if category(c)[0] not in "CZ" or c == " " else " " for c in str(value))


def print_run(run):
    status = "unfinished" if run["status"] == "running" else run["status"]
    print(f"Attempt #{run['id']} {status} | {run['finished'] or run['started']}")
    fields = ("checked", "inserted", "updated", "unchanged", "failed")
    counts = {k: run[k] for k in fields}
    counts["unfinished"] = len(IDS) - run["checked"] if run["checked"] is not None else None
    print("  ".join(f"{k}={v if v is not None else 'unknown'}" for k, v in counts.items()))
    if run["reason"]:
        print(f"{run['failed_id'] or 'Import'}: {clean(run['reason'])}")


def show(db, key):
    saved = read_record(db, key)
    if saved is None:
        print("No saved advisory for this ID.", file=sys.stderr)
        return 1
    record, collected = saved
    print(f"{key}  {SOURCE}{key}")
    print("Summary:", clean(record.get("summary") or "unknown"))
    print("Published:", record.get("published", "unknown"))
    print("Modified:", record["modified"])
    if "withdrawn" in record:
        print("Withdrawn:", record["withdrawn"])
    print("Collected (last content change):", collected)
    return 0


def inventory_status(data, demo):
    def counts(group, required=()):
        return " ".join(f"{k}={group.get(k, 0)}" for k in sorted(set(group) | set(required)))

    print("ChainPulse | MCP inventory |", "offline example" if demo else "live sources")
    print(clean(f"projects={data['projects']} remote-only={data['remote_only']} "
                f"repo-backed={data['repo_backed']} | {counts(data['project_types'])}"))
    print(clean(f"Coverage | {counts(data['coverage'])}"))
    print(clean(f"listings={data['listings']} | {counts(data['lifecycle'])}"))
    kinds = ("npm", "pypi", "mcpb")
    print(clean(f"Package types per listing | {counts(data['packages'], kinds)}"))
    checkpoints = {c["source_name"]: c for c in data["checkpoints"]}
    for run in data["runs"]:
        source = run["source_name"]
        title = "docker (archived)" if source == "docker" else source
        print(clean(f"{title} | {run['status']} at {run['finished_at'] or run['started_at']} | "
                    f"checked={run['items_checked']} inserted={run['items_inserted']} "
                    f"updated={run['items_updated']} unchanged={run['items_unchanged']}"))
        group = data["by_source"].get(source)
        if group:
            print(clean(f"  Saved listings={group['listings']} remote-only={group['remote_only']} "
                        f"repo-backed={group['repo_backed']} | {counts(group['packages'], kinds)}"))
        if source in checkpoints:
            point = checkpoints[source]
            print(clean(f"  Last complete refresh {point['last_success_at']}" +
                        (f" | updated_since={point['updated_since']}" if point["updated_since"] else "")))
        for warning in run["warnings"] or ([run["reason"]] if run["reason"] else []):
            print(clean(f"  Warning | {warning}"))


def inventory_show(project):
    print(clean(f"{project['display_name']} | {project['project_id']}"))
    print(clean(f"{project['project_type']} | {project['classification_source']} | "
                f"{project['coverage_status']}"))
    if project["canonical_repo_url"]:
        print(clean(f"Repository {project['canonical_repo_url']} "
                    f"{project['monorepo_path'] or ''}"))
    print(clean(f"First seen {project['first_seen_at']} | last checked {project['last_checked_at']}"))
    for row in project["listings"]:
        print(clean(f"{row['registry_source']} | {row['external_id']} | "
                    f"{row['version'] or 'no version'} | {row['lifecycle_status']} | "
                    f"{row['coverage_status']}"))
        print(clean(f"  {row['listing_url']}"))
        for field in ("source_published_at", "source_updated_at", "status_changed_at",
                      "is_latest", "collected_at", "raw_hash"):
            if row[field] is not None:
                print(clean(f"  {field}={row[field]}"))
        for field in ("packages", "remotes"):
            if row[field]:
                print(clean(f"  {field}={json.dumps(row[field], sort_keys=True)}"))


def inventory_command(args):
    from . import inventory, mcp_seeds

    def progress(page, count):
        if page == 1 or page % 50 == 0:
            print(f"Official Registry | page {page} | {count} listings staged", file=sys.stderr)

    path = inventory.store_path(args.demo)
    runs = []
    try:
        if args.command == "inventory-refresh":
            runs = mcp_seeds.refresh(args.source, offline=args.demo, max_pages=args.max_pages,
                                     progress=progress)
        if not path.exists():
            suffix = " --offline" if args.demo else ""
            print(f"No inventory. Run inventory-refresh{suffix} first.", file=sys.stderr)
            return 1
        if args.command == "inventory-show":
            project = inventory.show(path, args.key)
            if not project:
                print("No matching inventory project.", file=sys.stderr)
                return 1
            inventory_show(project)
        else:
            data = inventory.summary(path)
            if args.command == "inventory-status" and args.json:
                print(json.dumps(data, indent=2, sort_keys=True))
            else:
                inventory_status(data, args.demo)
        return int(any(r["status"] in ("failed", "interrupted") for r in runs))
    except (duckdb.Error, OSError, ValueError) as exc:
        print(clean(f"Inventory unavailable | {exc}"), file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Inventory refresh interrupted. Retry the same command.", file=sys.stderr)
        return 130


def main(argv=None):
    from .mcp_seeds import SOURCES

    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command")
    collect = commands.add_parser("inventory-refresh", help="Refresh public MCP server listings")
    collect.add_argument("--offline", dest="demo", action="store_true", help="Use isolated demo data")
    collect.add_argument("--source", choices=SOURCES, nargs="+", action="extend", help="Default is all")
    collect.add_argument("--max-pages", type=int, help="Cap Official Registry pages without checkpointing")
    summary = commands.add_parser("inventory-status", help="Read inventory counts and latest runs")
    summary.add_argument("--json", action="store_true")
    project = commands.add_parser("inventory-show", help="Inspect a project and its source listings")
    project.add_argument("key", metavar="id-or-name")
    for command in (summary, project):
        command.add_argument("--demo", action="store_true", help="Read the isolated offline inventory")
    dashboard = commands.add_parser("dashboard", help="Open local history and scan files in a browser")
    dashboard.add_argument("--demo", action="store_true", help="Start with the isolated offline example")
    dashboard.add_argument("--port", type=int, default=8765, help="Local port (default 8765)")
    for ecosystem in ("npm", "PyPI"):
        catalog = commands.add_parser(f"{ecosystem.lower()}-refresh", help=f"Refresh OSV {ecosystem}")
        catalog.add_argument("--archive", type=Path, help=f"Use a local OSV {ecosystem} all.zip instead")
        catalog.set_defaults(ecosystem=ecosystem)
    for feed, title in (("kev", "CISA KEV JSON"), ("epss", "FIRST EPSS CSV or CSV.gz")):
        command = commands.add_parser(f"{feed}-refresh", help=f"Refresh {title}")
        command.add_argument("--file", type=Path, help=f"Import a complete local {title}")
        command.set_defaults(feed=feed)
    scan = commands.add_parser("scan", help="Check local npm v3 and exact Python pins")
    scan.add_argument("lockfile", type=Path, nargs="?", help="package-lock.json or requirements.txt")
    scan.add_argument("--requirements", type=Path, help="Check plain Python name==version pins")
    scan.add_argument("--demo", action="store_true", help="Use the bundled five advisories")
    scan.add_argument("--json", action="store_true", help="Print the complete machine-readable report")
    scan.add_argument("--project", help="Stable project ID (defaults to a local directory identifier)")
    sync = commands.add_parser("refresh", help="Import the sample")
    status = commands.add_parser("status", help="Inspect the last import")
    detail = commands.add_parser("show", help="Inspect one saved advisory")
    detail.add_argument("id")
    parser.set_defaults(live=False)
    for command in (sync, status, detail):
        command.add_argument("--live", action="store_true", help="Use the separate OSV live store")
    args = parser.parse_args(argv)
    if args.command in ("inventory-refresh", "inventory-status", "inventory-show"):
        if args.command == "inventory-refresh" and args.max_pages is not None and args.max_pages < 1:
            parser.error("--max-pages must be positive")
        return inventory_command(args)
    if args.command == "dashboard":
        from .dashboard import serve
        try:
            serve(args.port, args.demo)
            return 0
        except (OSError, OverflowError, ValueError, duckdb.Error) as exc:
            print(f"Cannot start dashboard: {clean(exc)}", file=sys.stderr)
            return 1
    if hasattr(args, "feed"):
        from .feeds import refresh as refresh_feed
        try:
            meta = refresh_feed(args.feed, args.file)
        except (duckdb.Error, OSError, TypeError, ValueError) as exc:
            print(f"{args.feed.upper()} refresh failed: {clean(exc)}", file=sys.stderr)
            return 1
        print(f"{args.feed.upper()} | {meta['count']} CVEs | snapshot {clean(meta['date'])}"
              f" | collected {meta['collected']} | {meta['source']}")
        return 0
    if args.command == "scan":
        from . import report
        try:
            result = report.scan(args.lockfile, requirements=args.requirements,
                                 project=args.project, demo=args.demo)
            if args.json:
                print(json.dumps(result, indent=2))
            else:
                for line in report.lines(result):
                    print(clean(line))
            return 0
        except (duckdb.Error, OSError, TypeError, ValueError, RecursionError) as exc:
            print(f"Scan failed: {clean(exc)}", file=sys.stderr)
            return 1
    if hasattr(args, "ecosystem"):
        from .catalog import refresh_catalog
        try:
            meta = refresh_catalog(args.archive, ecosystem=args.ecosystem)
        except (duckdb.Error, OSError, ValueError) as exc:
            print(f"Catalog refresh failed: {clean(exc)}", file=sys.stderr)
            return 1
        state = "unchanged" if meta.get("unchanged") else "published"
        print(f"OSV {args.ecosystem} catalog {state} | {meta['source']} | collected {meta['collected']}"
              f" | checked {meta['checked']}")
        print(f"active={meta['active']} withdrawn={meta['withdrawn']}")
        return 0
    mode = "live" if args.live else "demo"
    path = Path(".chainpulse") / f"{mode}.duckdb"
    print(f"ChainPulse | {mode} | limited npm sample ({len(IDS)} IDs)")
    try:
        if args.command in (None, "refresh"):
            if args.live:
                from .live import refresh_live
                run = refresh_live(path)
            else:
                run = refresh(path)
            print_run(run)
            if run["status"] != "success":
                print("No changes committed. Check status and retry the same command.", file=sys.stderr)
                return 1
            print("IDs:", " ".join(IDS))
            return 0
        if not path.exists():
            print("No complete import. Run refresh" + (" --live" if args.live else "") + " first.")
            return int(args.command == "show")
        with duckdb.connect(str(path), read_only=True) as db:
            if args.command == "show":
                return show(db, args.id)
            attempt = latest(db)
            if attempt:
                print_run(attempt)
            success = latest(db, success=True)
            if success:
                print(f"Last success: #{success['id']} at {success['finished']}")
            else:
                print("No complete import.")
            failure = latest(db, success=False)
            if failure and attempt and failure["id"] != attempt["id"]:
                print("Last unsuccessful run:")
                print_run(failure)
            return 0
    except (duckdb.Error, OSError, ValueError) as exc:
        print(f"Cannot access sample: {clean(exc)}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
