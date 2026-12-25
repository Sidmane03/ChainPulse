# Phase 3 research · 2026-12-25

## Inputs and interpretation

- [CISA’s KEV mirror](https://github.com/cisagov/kev-data) publishes JSON with dateReleased, count and vulnerabilities[].cveID. Check the count, uniqueness and dates. Use the publisher's release date for provenance and local collection time for refresh age.
- [FIRST bulk data](https://www.first.org/epss/data.html) provides one gzip CSV for local use. A live check confirmed an HTTPS redirect on the same host, model_version and score_date in a comment, then cve,epss,percentile. Use the probability column. A missing row is unknown. No lookup should reveal project CVEs.
- [OSV schema](https://ossf.github.io/osv-schema/) supports affected-specific and record severity. Inspect matched entries only. The current npm catalog contains MAL identifiers from [OpenSSF](https://github.com/ossf/malicious-packages) and reporter metadata in malicious-packages-origins. A matching source ID, not summary text or a sibling alias, drives that signal.
- [cvss 3.6](https://pypi.org/project/cvss/3.6/) supports v2, v3 and v4 vectors. Use the library to avoid reimplementing scoring rules. Keep original vectors and source IDs. Bundle only synthetic enrichment for offline checks.

## Local policy

Use 10% and 1% as illustrative band floors for triage v1, not calibrated alert thresholds. A 35% finding outranks 0.2% even at lower severity. Within the top band 34% wins over 35% if more severe. Route unknown EPSS to a distinct review band between medium and low so a data gap is visible. Put missing severity after numeric severity within a band. Use deterministic source IDs on ties.

## Patterns and risk

Reuse atomic publication from chainpulse/catalog.py, UTC times from chainpulse/store.py and scan snapshots from chainpulse/report.py. Select only matched CVEs in a bulk local query. Warn on failed refresh and old data without altering old reports. The CLI sanitizes output. Bound network and decompressed inputs, validate before replacement and exercise corrupt data and retries. All 24 baseline tests passed.
