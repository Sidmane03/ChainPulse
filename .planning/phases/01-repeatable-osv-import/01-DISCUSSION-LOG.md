# Phase 1: Repeatable OSV import - Discussion Log

> For human review only. Use 01-CONTEXT.md for planning and research.

**Date:** 2026-12-24

**Areas selected:** The user selected all three areas in order, covering sample selection, local inspection and recovery.

## Sample selection

| Question | Option | Outcome |
|---|---|---|
| Which advisories? | Fixed IDs to compare the same records over time | Initially chosen, then reopened. Recommended independently under delegation. |
| Which advisories? | Most recently modified, with changing membership | Harder to compare across runs |
| Which advisories? | Small package list with varying record count | Less predictable sample size |
| First run | Bundled offline sample with explicit live refresh | Recommended under delegation |
| First run | Live by default with separate offline demo | Depends on connectivity |
| First run | Explicit mode on every import | Extra decision for beginners |

The user asked the assistant to reconsider the earlier selection and make the remaining choices based on the project goals. The assistant recommended five fixed IDs and separate demo and live data to keep examples predictable.

## Local inspection

Delegated without further questions. The assistant chose a concise command-line summary, inspection by ID and clear separation between the latest attempt and last complete refresh. A web interface would duplicate later dashboard work.

## Recovery

Delegated without further questions. The assistant chose to preserve the last complete sample, log failures independently and retry the small batch in full. Partial progress tracking adds little value for five IDs.

## Agent discretion

Delegation applies to this discussion. It does not approve implementation. Specific records, storage details and command names remain open for the plan.

## Deferred Ideas

No new requests. The approved roadmap still governs later work.
