# Phase 3 — Explainable triage

Gathered 2026-12-25. The user delegated remaining choices and requested immediate Phase 3 execution.

<domain>

## Phase Boundary

Rank existing npm findings locally using attributed malicious package reports, CISA KEV, FIRST EPSS and CVSS. Keep evidence reproducible across scans.

</domain>

<decisions>

## Implementation Decisions

### User choices

- **D-01** Place matched malicious package reports first even without a CVE, then known exploitation in KEV.
- **D-02** For remaining cases use descending EPSS bands, then higher CVSS severity, then higher exact EPSS, then package, version and advisory ID. Choose boundaries with examples when planning.
- **D-03** Rank each CVE separately. Show all and identify the one driving the grouped finding. Never combine scores across CVEs.

### Delegated choices

- **D-04** Prefer the most recent supported CVSS specification, then the highest valid score for that version. Keep every source visible. Only use evidence attributable to the matched version.
- **D-05** Refresh KEV and EPSS independently. Retain a dated good snapshot with a warning after failure. Missing data stays unknown, distinct from zero or absence in a valid catalog.
- **D-06** Give a short plain-language reason first, then dated evidence per CVE, severity provenance and full JSON. Preserve history. Keep live and example inputs separate.

</decisions>

<canonical_refs>

## Canonical References

- `.planning/ROADMAP.md`
- `.planning/REQUIREMENTS.md`
- `.planning/PROJECT.md`
- `.planning/STATE.md`
- `AGENTS.md`
- `.planning/phases/01-repeatable-osv-import/01-CONTEXT.md`
- `.planning/phases/02-first-npm-project-report/02-CONTEXT.md`
- `README.md`
- <https://google.github.io/osv.dev/data/>
- <https://ossf.github.io/osv-schema/>
- <https://github.com/cisagov/kev-data>
- <https://www.first.org/epss/>
- <https://www.first.org/cvss/user-guide>

</canonical_refs>

<code_context>

## Existing Code Insights

Reuse chainpulse/catalog.py alias groups, chainpulse/report.py matching, JSON history and text output, chainpulse/__main__.py CLI and the DuckDB snapshot pattern. Keep independent feed failures visible. Extend tests/test_report.py coverage with offline fixtures.

</code_context>

<specifics>

35% EPSS and CVSS 6.5 beats 0.2% and 9.8. For 35% versus 34% in the same band, higher CVSS wins.

</specifics>

<deferred>

PyPI, dashboard and MCP remain outside Phase 3.

</deferred>
