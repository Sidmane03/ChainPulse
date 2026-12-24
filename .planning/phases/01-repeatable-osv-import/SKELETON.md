# Walking Skeleton — ChainPulse

**Phase** 1 · **Prepared** 2026-12-24 · **Status** Proposed, awaiting approval

## Capability to prove end to end

A developer runs `python -m chainpulse` offline, sees five imported records, closes the process and inspects one stored advisory by ID. A repeat run reports five unchanged records.

## Architectural decisions

| Concern | Choice | Reason |
|---|---|---|
| User interaction | argparse commands and text output | A terminal is enough to inspect an import. |
| Local store | DuckDB file per mode | Real persistence, transactional writes and demo isolation without a service |
| Live input | Five fixed OSV lookups via HTTPX | Small, explicit network scope with the same comparison logic as offline data |
| Authentication | No accounts or keys | Local use and public advisory reads |
| Local development | Python 3.12 virtual environment at the repository root | Reproducible Windows workflow with two direct third-party dependencies |

## Stack touched in Phase 1

- [ ] Install dependencies in an isolated environment and run offline tests.
- [ ] Route a terminal command to a real import, database write and subsequent independent read.
- [ ] Inspect one saved ID without touching the network.
- [ ] Run an explicit live refresh against mocked responses and demonstrate rollback and retry.

## Later slices

Phase 2 expands coverage and matches npm lockfiles. Phase 3 adds ranking. Phase 4 adds Python pins. Phase 5 introduces dashboard interaction and per-project history. No hosted deployment, web UI, MCP or project risk verdict in Phase 1.
