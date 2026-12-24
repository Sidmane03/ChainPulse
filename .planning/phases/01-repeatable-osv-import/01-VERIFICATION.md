---
phase: 01-repeatable-osv-import
verified: 2026-12-24
status: passed
score: 3/3
requirements: [SYNC-01, SYNC-02, SYNC-03]
---

# Phase 1 verification — Repeatable OSV import

**Result** — Both plans complete. All three roadmap outcomes were observed.

| Requirement | Proof | Result |
|---|---|---|
| SYNC-01 | Offline CLI launches as a separate process, imports five IDs and reads the saved advisory, dates and URL on the next invocation. A live lookup for GHSA-35jh-r3h4-6jhm preserved the exact modified value 2026-10-17T02:55:38.085813876Z. | Passed |
| SYNC-02 | test_replay_and_timestamp_ties showed 5 inserts, then 5 unchanged for reordered keys, 2 updates and 3 unchanged with equal times, then 5 unchanged. Two isolated public live runs independently showed 5 inserts and 5 unchanged. | Passed |
| SYNC-03 | Child exit after the first read, injected pre-commit failure, missing sample, network failures and competing writer tested. Committed state survived. Recovery matched a clean five-record import and kept earlier attempts. | Passed |

## Reproduction

From the repository root with the project environment active, run `python -m unittest discover -s tests -v`. Fourteen tests passed. See [README](../../../README.md) for the isolated demo and live commands. The public smoke run used a temporary working directory. Tests use simulated failures and require no external service.

## Decision coverage

- D-01 through D-03 — sample membership, separate mode files, canonical JSON comparison.
- D-04 through D-06 — summary counts, offline detail view and last success separate from latest attempt.
- D-07 through D-09 — atomic publication, recorded interruption and retry from the previous complete state.

The pre-wave text matcher did not recognize descriptive key links. Exercised those paths directly with CLI tests and a live invocation. No unresolved phase gaps. The store follows only five advisory IDs. New advisory discovery and project matching belong to Phase 2.
