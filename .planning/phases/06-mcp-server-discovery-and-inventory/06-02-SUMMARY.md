---
phase: 06-mcp-server-discovery-and-inventory
plan: "02"
subsystem: inventory
tags: [cli, httpx, mcp, npm]
requires:
  - phase: 06-01
    provides: isolated collector transactions and shared project identity
provides:
  - Four secondary discovery sources with offline equivalents
  - Inventory refresh, status and detail commands and a disposable demo
affects: [07, 09, 12]
tech-stack:
  added: []
  patterns: [fixed public endpoints, source-specific failure isolation]
key-files:
  created: [chainpulse/mcp_seeds.py, examples/inventory_demo.py, tests/test_mcp_seeds.py]
  modified: [chainpulse/__main__.py, chainpulse/inventory.py, tests/test_cli.py, README.md]
key-decisions:
  - "Read the archived Docker definitions in one bounded in-memory ZIP to avoid hundreds of file requests."
  - "Show project totals separately from per-source listing counts."
requirements-completed: [DISC-02, DISC-03, DISC-04]
duration: 6min
completed: 2026-12-26
---

# Phase 6 plan 2 summary

The CLI combines the Official MCP Registry, reference servers, Docker catalog, Awesome MCP Servers and npm Search in one local inventory. Users can inspect every contributing listing for a project.

## Performance

One task changed seven files between 09:51 and 09:58 UTC on 2026-12-26.

## Task commits

- `7f28291` implements secondary collectors, CLI commands, examples, documentation and tests.

## Decisions made

- GitHub REST receives the optional token only for its reference directories endpoint. Failures never echo raw HTTP messages. A failed source keeps its previous rows and checkpoint while other sources run.
- [Docker archived its repository](https://github.com/docker/mcp-registry). Treat its definitions as historical leads. Read literal fields from bounded server definitions without extracting files or executing YAML.
- Deduplicate repo and subdirectory identities. Keep separate external IDs, lifecycle metadata, and source dates. A source may supply multiple listings for one project.

## Verification

All 67 tests passed. The temporary demo merges 14 listings into nine projects. Four catalogs share the notes project. Simulating a GitHub 429 preserves the two reference server listings. Tests cover token scope, echoed credentials, source filters, terminal controls, archive limits and offline isolation.

A temporary unauthenticated live check returned 7 reference, 327 Docker, 5,053 Awesome and 250 npm listings. Those 5,637 listings resolved to 5,470 projects before adding official data.

## Deviations from Plan

The README now documents the commands. A small addition to the summary query separates listing breakdowns for each registry from unique project totals. Docker uses the public archive for a single bounded read of the definitions.

## Issues Encountered

No outstanding implementation blockers.

## Next Phase Readiness

Repository-backed projects have stable IDs and optional subdirectories for future read-only manifest collection. All examples work without credentials.

## Self-Check: PASSED
