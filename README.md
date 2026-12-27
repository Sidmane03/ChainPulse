# ChainPulse

Local software supply chain threat intelligence for developers. ChainPulse maps public advisories to the exact package versions in your dependency files, ranks what deserves investigation first, and builds a deduplicated local inventory of public Model Context Protocol (MCP) servers.

> **Evidence boundary:** An input file records a declared version—it cannot prove installation, runtime reachability, or compromise. ChainPulse never installs scanned packages, runs untrusted code, or contacts listed remote MCP servers.

## What's in ChainPulse today

- **Dependency Scanner & Local Dashboard (`v1.0`):** Scans *your* `package-lock.json` v3 and exact `requirements.txt` pins (`name==version`) against local OSV catalogs, enriched with OpenSSF malicious reports, CISA KEV, FIRST EPSS, and CVSS. Includes per-project scan history and trends in a local web UI.
- **Dependency-First Watchlist (`v2.0 Phase 6.5`):** Automatically discovers the most widely used shared dependencies across core MCP & AI-agent packages (npm & PyPI), matches them against local OSV/KEV/EPSS snapshots, and displays ranked advisories in the CLI and dashboard **Ecosystem** tab.
- **MCP Server Inventory (`v2.0 Phase 6`):** Discovers and deduplicates *public* MCP servers from five registries into a separate DuckDB inventory. Repo-first dependency mapping for those servers remains open for Phase 7.

## Quick Start

Requires **Python 3.12+**.

### 1. Install

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
# Optional: register the `chainpulse` CLI command in the venv
.\.venv\Scripts\python.exe -m pip install -e .
```

### 2. Run on Windows (`run.ps1`)

```powershell
.\run.ps1 ui                 # Open local web dashboard (http://127.0.0.1:8765/)
.\run.ps1 ui --demo          # Open dashboard with fictional Atlas Checkout demo
.\run.ps1 mcp                # Quick live MCP refresh (2 pages) + status
.\run.ps1 mcp-full           # Full live MCP refresh (all 5 sources) + status
.\run.ps1 mcp-demo           # Offline synthetic MCP inventory + status
.\run.ps1 mcp-status         # Show saved MCP inventory status
.\run.ps1 mcp-show <name>    # Inspect a project/listing by name or ID
.\run.ps1 watch              # Refresh MCP/agent dependency watchlist
.\run.ps1 watch-demo         # Offline synthetic dependency watchlist
.\run.ps1 watch-findings     # Show ranked advisories for tracked deps
.\run.ps1 watch-deps         # List most widely used MCP/agent deps
.\run.ps1 scan <file>        # Scan a package-lock.json or requirements.txt
```

### 3. Run cross-platform (CLI)

If you ran `pip install -e .`, invoke `chainpulse` directly; otherwise use `python -m chainpulse`.

```bash
# Explore the offline dashboard demo (no network or feeds required)
python -m chainpulse dashboard --demo

# Explore the offline MCP inventory demo (14 synthetic listings, 9 projects)
python -m chainpulse inventory-refresh --offline
python -m chainpulse inventory-status --demo --json
python -m chainpulse inventory-show demo.example/notes --demo
```

## Full Workflow

### Scan your own project

Refresh the local advisory and enrichment snapshots (stored in `.chainpulse/`), then scan:

```bash
python -m chainpulse npm-refresh
python -m chainpulse pypi-refresh
python -m chainpulse kev-refresh
python -m chainpulse epss-refresh

python -m chainpulse scan path/to/package-lock.json --requirements path/to/requirements.txt --project my-app
python -m chainpulse dashboard
```

- Each feed is validated and stored in its own DuckDB file (`.chainpulse/npm.duckdb`, `pypi.duckdb`, `kev.duckdb`, `epss.duckdb`). A failed refresh preserves the last valid snapshot.
- `scan` also accepts `--json` for machine-readable output and `--demo` for the bundled five-record sample.
- Coverage warns when a feed check is older than 48 hours, when entries are skipped (ranges, markers, URLs, extras, editables), or when range evidence is unresolved.
- A lockfile with duplicate JSON keys is rejected before saving a scan. Check the file for a merge conflict or regenerate it. npm entries with malformed registry URLs or nonstandard ports appear under skipped entries.

### Triage priority order (`triage-v1`)

| Order | Priority | Basis |
|---|---|---|
| 1 | **Malicious** | Matching [OpenSSF malicious-packages](https://github.com/ossf/malicious-packages) `MAL` report via OSV |
| 2 | **Known exploited** | Matching CVE listed in [CISA KEV](https://github.com/cisagov/kev-data) |
| 3 | **High** | [FIRST EPSS](https://www.first.org/epss/) >= 10% |
| 4 | **Medium** | EPSS >= 1% and < 10% |
| 5 | **Review** | Unknown exploit likelihood |
| 6 | **Low** | EPSS < 1% |

Ties within a band break by highest CVSS vector score (preferring v4.0, then 3.1, 3.0, 2.0), then exact EPSS, then package/version/group ID.

### Refresh the dependency-first MCP & AI-agent watchlist

Discovers shared runtime dependencies across 28 curated MCP & AI-agent anchors via zero-auth npm/PyPI APIs (+ optional local `inventory.duckdb` counts), then correlates them against your local OSV/KEV/EPSS databases:

```bash
python -m chainpulse watchlist-refresh
python -m chainpulse watchlist-status
python -m chainpulse watchlist-packages --limit 20
python -m chainpulse watchlist-findings --category mcp --sort priority --limit 20
python -m chainpulse watchlist-findings --since 2026-01-01 --sort recent
```

To automate daily updates on Windows, schedule `run.ps1 watch` in **Task Scheduler** (or `python -m chainpulse watchlist-refresh` in `cron` on Linux/macOS). Open the **Ecosystem** tab in the dashboard to filter interactively by category, ecosystem, priority, publish date, and search term.

### Refresh the MCP server inventory

```bash
# Quick limited live refresh
python -m chainpulse inventory-refresh --source official reference --max-pages 2
python -m chainpulse inventory-status
python -m chainpulse inventory-show filesystem

# Full refresh across all five sources (official, reference, docker, awesome, npm)
python -m chainpulse inventory-refresh
```

| Source | Description |
|---|---|
| `official` | [Official MCP Registry](https://modelcontextprotocol.io/registry/registry-aggregators) (CC0 1.0 metadata) |
| `reference` | [MCP reference servers](https://github.com/modelcontextprotocol/servers) (optional `GITHUB_TOKEN` raises rate limit) |
| `docker` | [Archived Docker MCP registry](https://github.com/docker/mcp-registry) (historical leads only) |
| `awesome` | [Awesome MCP Servers](https://github.com/punkpeye/awesome-mcp-servers) |
| `npm` | First 250 [npm search results](https://registry.npmjs.org/-/v1/search?text=mcp-server&size=250) |

See [.env.example](.env.example) for the optional `GITHUB_TOKEN` configuration.

## Reproducible Offline Examples

```bash
python -m examples.dashboard_demo    # Synthetic multi-scan dashboard trends
python -m examples.triage_demo       # Priority change from a single EPSS update
python -m examples.coverage_demo     # Mixed npm/PyPI coverage & prerelease ordering
python -m examples.inventory_demo    # MCP inventory + simulated HTTP 429 recovery
python -m examples.watchlist_demo    # Dependency-first watchlist + HTTP 429 recovery
```

## Project Layout

```text
chainpulse/        Core Python package, CLI, DuckDB stores, and local dashboard UI
  data/            Bundled synthetic/sample advisory and MCP fixtures
  web/             Local HTML/CSS/JS dashboard assets (no external build step)
examples/          Reproducible offline demos and sample lockfile
tests/             Unit and recovery tests (unittest)
docs/research/v2/  Architecture and ecosystem research notes for v2.0
.planning/         Project roadmap, phase plans, reviews, and verification logs
run.ps1            Windows PowerShell quick launcher
```

Local runtime databases live in `.chainpulse/` and are ignored by Git.

## Tests

```bash
python -m compileall -q chainpulse examples tests
python -m unittest discover -s tests -v
```

## Security & Privacy

- The dashboard binds to `127.0.0.1` and processes uploads in memory. The browser request limit is 16 MiB. The CLI accepts up to 64 MiB per file.
- Saved history in `.chainpulse/history.duckdb` retains dependency observations and input references; keep it private.
- See [SECURITY.md](SECURITY.md) for reporting vulnerabilities and [CONTRIBUTING.md](CONTRIBUTING.md) for contribution guidelines.

## Data Credits & License

- **Code:** Licensed under the [MIT License](LICENSE).
- **Bundled sample data** (`chainpulse/data/npm.json`): Five advisory records from the [GitHub Advisory Database](https://github.com/advisories) via [OSV](https://google.github.io/osv.dev/data/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- **External public sources:** OSV, OpenSSF malicious-packages, CISA KEV, FIRST EPSS, CVSS, Official MCP Registry (CC0 1.0), MCP reference servers, archived Docker MCP registry, Awesome MCP Servers, and npm search. Consult each source's license before redistributing records.
