# Phase 3 — Explainable triage discussion log

2026-12-25. Audit only. The user selected all four topics, confirmed the priority order and then delegated all remaining choices during grouped evidence. They asked for immediate execution.

## Priority order

| Question | Selected | Alternatives |
|---|---|---|
| Which comes first, a malicious report without a CVE or a KEV listing? | Malicious package first, then KEV. A report on the version itself needs no CVE score. | Equal top priority with stable ties. KEV first to prioritize known exploitation. You decide and document the rationale. |
| A has 35% EPSS and CVSS 6.5. B has 0.2% EPSS and CVSS 9.8. Neither is malicious or in KEV. Which comes first? | A first. Prioritize high exploitation likelihood, then use severity for similar cases. | B first on critical severity. Same band for high likelihood or critical severity. You decide and document the rationale. |
| How should 35% and 34% EPSS compare if the latter has much higher severity? | Use EPSS bands, then CVSS within each band. Choose cutoffs with examples during planning. | Exact EPSS before severity. One high EPSS cutoff, then severity. You decide and document the rationale. |
| How are ties in EPSS band and CVSS broken? | Higher exact EPSS, then package, version and advisory ID. | Package, version and advisory ID only. You decide and document the rationale. |

## Grouped evidence

| Question | Selected | Alternatives |
|---|---|---|
| Which CVE determines priority? | Rank CVEs separately and show all. Highest-ranked wins. | Combine maximum signals from different CVEs. You decide and document the rationale. |
| Same CVE and CVSS version but conflicting scores? | Delegated. Use higher score, show both. | Leave disputed score out. Use fixed source order. You decide and document the rationale. |

## Agent discretion

The user wanted recommendations for unfamiliar terms. Use the highest score among matching sources on the preferred CVSS version. Keep dated prior data with warnings on refresh failure, and show a short reason followed by detailed evidence. The last two topics were delegated without further questions.

## Deferred ideas

None added.
