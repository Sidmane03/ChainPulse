---
phase: 03-explainable-triage
plan: "01"
subsystem: feeds
requires: []
provides: [Independent KEV and EPSS refresh, dated bulk lookup]
affects: [03-02]
key-files:
  created: [chainpulse/feeds.py, tests/test_feeds.py]
  modified: [chainpulse/__main__.py]
requirements-completed: [INTEL-02, INTEL-03]
completed: 2026-12-25
---

# Independent feeds

Commit f2df057. Built two local refresh commands with staging, validation and last-good recovery. Four offline tests passed. Live KEV returned 1,867 CVEs and EPSS returned 434,330 scores. Scans will use local lookups in 03-02. One writer at a time per feed.
