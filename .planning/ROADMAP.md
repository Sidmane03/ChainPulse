# Roadmap: ChainPulse

**Approved** · 2026-12-24 · 21 MVP requirements across five increments

## Overview

The MVP moves from a small local advisory import to a dashboard that answers two questions. Which recorded versions deserve attention first? What changed since the last complete scan?

**Approval history** — The user approved the roadmap and requested execution of the two Phase 1 plans on 2026-12-24.

## Phases

- [x] **Phase 1: Repeatable OSV import** — Inspect a small, refreshable set of npm advisories locally. (completed 2026-12-24)
- [x] **Phase 2: First npm project report** — Identify affected npm versions recorded in a local lockfile. (completed 2026-12-24)
- [x] **Phase 3: Explainable triage** — Decide which npm findings need attention first and understand why. (completed 2026-12-25)
- [x] **Phase 4: PyPI and coverage** — Analyze pinned Python dependencies alongside npm and see what was checked. (completed 2026-12-25)
- [x] **Phase 5: Dashboard and project trends** — Triage a local project and see how its findings changed across scans. (completed 2026-12-25)

## Phase Details

### Phase 1: Repeatable OSV import
**Goal:** Inspect a small, refreshable set of npm advisories locally.

**Mode:** mvp

**Depends on:** None

**Requirements:** SYNC-01, SYNC-02, SYNC-03

**Plans:** 2/2 plans complete

- [x] Wave 1 · [01-01 Offline import and inspection](phases/01-repeatable-osv-import/01-01-PLAN.md) — Persist five records, replay changes and inspect saved evidence.
- [x] Wave 2 · [01-02 Live refresh and recovery](phases/01-repeatable-osv-import/01-02-PLAN.md) — Reuse the first plan's importer, isolate live data and prove retry behavior.

**Success Criteria**:

1. Inspect an npm sample import with its scope, IDs, source links, counts and collection time. Source publication and modification dates remain distinct and absent dates remain unknown.
2. Replay the same input, then introduce two changes with the same timestamp. Only the changed records are updated, exactly once each.
3. Interrupt a refresh and retry. The resulting records match a clean uninterrupted run and the failed run remains visible.

### Phase 2: First npm project report
**Goal:** Identify affected npm versions recorded in a local lockfile.

**Mode:** mvp

**Depends on:** Phase 1

**Requirements:** DATA-01, DATA-02, NPM-01, NPM-02

**Plans:** 2/2 plans complete

- [x] [02-01 npm catalog and alias groups](phases/02-first-npm-project-report/02-01-PLAN.md)
- [x] [02-02 lockfile report and history](phases/02-first-npm-project-report/02-02-PLAN.md)

**Success Criteria**

1. Refresh the npm dataset and inspect a local report for a v3 lockfile with scoped, nested and multiple recorded versions.
2. An affected version appears and a version at the fixed boundary does not. Unsupported entries are identified.
3. Two aliased advisories yield one finding for the same package version with both references. A related but distinct advisory stays separate.
4. Withdraw a fixture advisory that no longer carries ecosystem metadata and confirm its evidence stops contributing to active matches.
5. Trace both matched and unmatched versions to a dated input and a stable project ID and type. Rechecking a changed file preserves the earlier observations.

### Phase 3: Explainable triage
**Goal:** Decide which npm findings need attention first and understand why.

**Mode:** mvp

**Depends on:** Phase 2

**Requirements:** INTEL-01, INTEL-02, INTEL-03, RISK-01, RISK-02

**Plans:** 2/2 plans complete

**Success Criteria**

1. Refresh KEV and EPSS independently. Inspect dates, severity provenance and reasons next to each enriched result.
2. A malicious package report lacking a CVE remains visible. Missing scores display as unknown, including during a failed refresh with no prior snapshot.
3. Repeat a report with unchanged inputs and get the same order and reasons. Changing a single signal in the example produces the documented effect.

### Phase 4: PyPI and coverage
**Goal:** Analyze pinned Python dependencies alongside npm and see what was checked.

**Mode:** mvp

**Depends on:** Phase 3

**Requirements:** PYPI-01, PYPI-02, COVER-01

**Plans:** 2/2 plans complete

**Success Criteria**

1. Refresh PyPI independently, then inspect matches for normalized names and exact pins, including a fixed boundary and a prerelease case.
2. Analyze a project with both files. Identical names from different ecosystems stay separate and only listed Python pins count toward coverage.
3. Compare a complete run with zero findings to an incomplete run containing an unsupported specifier or unavailable source. Counts and warnings explain the difference.

### Phase 5: Dashboard and project trends
**Goal:** Triage a local project and see how its findings changed across scans.

**Mode:** mvp

**Depends on:** Phase 4

**Requirements:** UI-01, UI-02, UI-03, HIST-01, HIST-02, DEMO-01

**Plans:** 2/2 plans complete

- [x] Wave 1 · [05-01 History and offline example](phases/05-dashboard-and-project-trends/05-01-PLAN.md)
- [x] Wave 2 · [05-02 Local dashboard](phases/05-dashboard-and-project-trends/05-02-PLAN.md) depends on 05-01.

**Success Criteria**

1. Open a local report, combine and reset filters, and follow a finding to its recorded version, evidence, priority reasons and reported fix if available.
2. Complete two scans of the same sample project and see priority counts and new, persistent and no-longer-observed findings. A different project never contributes to the comparison.
3. An incomplete scan displays warnings without replacing the prior complete baseline. One scan alone shows a baseline without an invented trend.
4. Reproduce the two-scan demonstration offline from the documented examples, with no paid services or LLM.

## Delivery conventions

- Run phases in sequence. Each phase needs focused automated checks, a reproducible offline example and an explanation of significant design choices.
- Prefer one embedded store and a simple local report until the dashboard needs an API. Use one documented ranking policy with stable tie breaking. Select thresholds with example cases when planning triage.
- Keep the first history view project-specific. Compare ecosystem, package, recorded version and advisory identity, preserving aliases when the preferred display ID changes. A drop in findings alone does not prove remediation.
- See [deferred features](REQUIREMENTS.md#v2-requirements) for post-MVP options. No deployment, scheduled jobs or paid services are required.

## After the MVP

Extend the same project history to public or authorized MCP server and agentic AI repositories. First capture revision-linked manifests and metadata snapshots. Then correlate version observations with publication dates, malicious package reports and metadata changes. Show the sources and uncertainty behind each timeline entry, as described in [Project direction](PROJECT.md#post-mvp-direction). No MCP-specific work is part of the five increments.

## Progress

| Phase | Plans complete | Status | Completed |
|---|---|---|---|
| 1. Repeatable OSV import | 2/2 | Complete    | 2026-12-24 |
| 2. First npm project report | 2/2 | Complete    | 2026-12-24 |
| 3. Explainable triage | 2/2 | Complete    | 2026-12-25 |
| 4. PyPI and coverage | 2/2 | Complete    | 2026-12-25 |
| 5. Dashboard and project trends | 2/2 | Complete    | 2026-12-25 |
