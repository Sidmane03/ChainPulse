---
phase: 06-mcp-server-discovery-and-inventory
verified: 2026-12-26T10:02:50Z
status: passed
score: 6/6 must-haves verified
overrides_applied: 0
requirements: [DISC-01, DISC-02, DISC-03, DISC-04]
---

# Phase 6 verification

ChainPulse builds a deduplicated MCP inventory in a separate DuckDB file. The same CLI supports a reproducible offline inventory.

## Goal achievement

| Observable outcome | Result | Evidence |
|---|---|---|
| Official Registry sync preserves checkpoints and v1 files | Passed | A full temporary refresh, a capped run and incremental replay succeeded. Interruption and rollback tests preserved prior data. |
| Four secondary sources share canonical projects while retaining provenance | Passed | All four live sources returned records. The synthetic notes project has four source listings. Reference subdirectories remain distinct. |
| Remote-only and bundle entries are explicitly unchecked | Passed | Fixture tests preserved remote URL and package metadata. Mock HTTP requests went only to the fixed catalog endpoints. |
| Offline refresh reports coverage, types and throttling | Passed | The CLI returned 14 listings, nine projects, one remote-only and four repository-backed projects. A disposable HTTP 429 example retained both prior reference rows. |
| Plan 06-01 preserves lifecycle changes and normalized identity across replay | Passed | A changed status updates once. A stale version cannot reverse it. GitLab group URLs, GitHub alias URLs and monorepo paths have focused coverage. |
| Plan 06-02 works with anonymous access and isolated source failures | Passed | Live secondary imports used no token. Tests checked credential scope and non-persistence, redirects, archive limits and independent success during GitHub throttling. |

## Required artifacts and key links

Both SDK artifact checks passed for all four declared files. All three key links passed. The committed implementation includes `ac324f6`, `7f28291`, `2a6ba58` and `e7dd555`.

| Artifact | Data flow verified |
|---|---|
| `chainpulse/inventory.py` | Uses `store.now` for local observations, validates source dates separately, releases the database for HTTP, then publishes listings, run counts and the checkpoint in one transaction. |
| `chainpulse/data/mcp_inventory_sample.json` | Supplies nine synthetic Official Registry responses to the same validator, with isolated storage. |
| `chainpulse/mcp_seeds.py` | Parses reference directories, bounded Docker definitions, Markdown and npm JSON. Calls shared normalization and collection, which invokes the batch upsert. |
| `chainpulse/__main__.py` and `examples/inventory_demo.py` | Refresh, status and lookup read the selected inventory. The example simulates a failed refresh without touching persistent stores. |

## Behavioral checks

Commands ran from the repository root using the existing Python 3.12 virtual environment. Store checks ran in temporary working directories.

| Command | Outcome |
|---|---|
| `python -m compileall -q chainpulse examples tests` | Passed |
| `python -m unittest discover -s tests -p "test_*.py" -v` | 70 tests passed in 32.849 seconds, including all 52 original tests |
| `python -m chainpulse inventory-refresh --offline` | 14 listings, nine projects. The only persistent file in the temporary test directory was inventory-demo.duckdb. |
| `python -m chainpulse inventory-status --demo --json` | Valid JSON. Nine official, two reference and one each from Docker, Awesome and npm. |
| `python -m chainpulse inventory-show demo.example/notes --demo` | Four independent listings, a shared canonical repository and one project ID |
| `python -m examples.inventory_demo` | Simulated HTTP 429 and Retry-After of 30 seconds. Data and checkpoints survived. |

## Live observations on 2026-12-26

- An uncapped refresh of the [Official MCP Registry](https://modelcontextprotocol.io/registry/registry-aggregators) completed between 09:48 and 09:59 UTC. It stored 106,653 listings for 95,027 projects, including 41,623 remote-only and 51,503 repository-backed projects. Package counts by listing included 23,894 npm, 7,210 PyPI and 2,913 MCPB.
- The full traversal preceded the review correction. To verify the corrected window without repeating a full download, a temporary checkpoint was seeded at the previous run's start. The live incremental fetch returned 45 listings. The follow-up saw four unchanged entries and zero inserts or updates.
- A separate temporary secondary import returned 7 reference, 327 Docker, 5,053 Awesome and 250 npm listings, mapping to 5,470 projects. These totals cannot be added to the official count because the sources overlap.
- The [Docker registry](https://github.com/docker/mcp-registry) is archived. Its entries are historical leads. npm Search is a limited seed set. No remote MCP endpoints or package downloads were requested.

## Requirements coverage

| Requirement | Plan | Result |
|---|---|---|
| DISC-01 | 06-01 | Passed, incremental isolated storage |
| DISC-02 | 06-02 | Passed, secondary import and provenance |
| DISC-03 | 06-01 and 06-02 | Passed, unchecked inventory metadata |
| DISC-04 | 06-01 and 06-02 | Passed, offline reproduction and warnings |

## Review and limitations

[Code review](06-REVIEW.md) found two replay issues, both reproduced and fixed before verification. No unresolved findings or human verification steps remain. Schema drift check passed. The optional structural comparison skipped because there is no STRUCTURE.md baseline. The full sync stages validated records in memory. A capped run persists partial data and restarts from the last complete checkpoint on retry. Inventory status does not establish dependency exposure or runtime behavior.
