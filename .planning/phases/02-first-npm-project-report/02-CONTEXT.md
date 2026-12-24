# Phase 2: First npm project report

Gathered 2026-12-24. The user authorized planning and execution together and delegated optional discussion.

<domain>
## Phase Boundary

Produce a local dependency report from npm lockfile v3 using the OSV npm corpus. Preserve project history and flag unsupported inputs. No scoring or service deployment.
</domain>

<decisions>
## Implementation Decisions

- **D-01:** Keep Phase 1 stores intact. Add an explicit npm snapshot refresh, with local archive input for tests, conditional remote download and atomic replacement. Preserve the old catalog on failure.
- **D-02:** Treat a validated ecosystem snapshot as authoritative for current coverage. Exclude withdrawn records even when affected metadata disappears. Group active advisories via explicit aliases only. Keep source evidence.
- **D-03:** Read local v3 registry entries without fetching or executing dependencies. Preserve scoped names, paths, exact versions and distinct nested versions. Report unsupported sources and ranges explicitly.
- **D-04:** Provide text and JSON output with project identity, coverage, evidence and dates. Save matched and unmatched observations per scan. Offer a clearly labeled offline demo.
</decisions>

<canonical_refs>

- .planning/ROADMAP.md and .planning/REQUIREMENTS.md — Phase 2, DATA-01, DATA-02, NPM-01, NPM-02.
- .planning/PROJECT.md and .planning/phases/01-repeatable-osv-import/01-CONTEXT.md — historical observations and provenance.
- [OSV exports](https://google.github.io/osv.dev/data/), [schema](https://ossf.github.io/osv-schema/) and [npm v3](https://docs.npmjs.com/cli/v11/configuring-npm/package-lock-json/).
</canonical_refs>

<code_context>
Reuse chainpulse/__main__.py routing, sample.py data, store.py UTC timestamps, DuckDB and standard-library tests. The five-ID restriction applies to the earlier importer only.
</code_context>

<specifics>
Reproduce a scoped and nested fixture with duplicate advisory references, fixed versions and a withdrawal.
</specifics>

<deferred>
KEV, EPSS, priority, PyPI, UI and MCP remain in later work.
</deferred>
