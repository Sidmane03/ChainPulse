# ChainPulse

Inspect a limited sample of five public npm advisories from OSV. This first increment demonstrates repeatable data collection. It does not assess a project or give a security verdict.

## Run locally

From the repository root with Python 3.12 in PowerShell, install the dependencies once.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$py = ".\.venv\Scripts\python.exe"
```

After setup the demo works offline. In a new terminal set `$py` again or use the interpreter path directly.

```powershell
& $py -m chainpulse
& $py -m chainpulse status
& $py -m chainpulse show GHSA-35jh-r3h4-6jhm
& $py -m chainpulse refresh
```

A fresh demo reports `inserted=5`. The second import reports `unchanged=5`. The default invocation is equivalent to `refresh`. Run commands from the same directory to use the same local DuckDB file in `.chainpulse/demo.duckdb`.

Fixed IDs make it possible to distinguish a record changing from the sample changing. Only new or changed advisory rows are written. JSON object key order and formatting do not count as changes. The local collection time records when the current content was saved. It stays separate from source publication and modification times and the most recent check.

## Data credits

[Five advisory records](chainpulse/data/npm.json) from the [GitHub Advisory Database](https://github.com/advisories) via [OSV](https://google.github.io/osv.dev/data/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Retrieved 2026-12-24 UTC. The snapshot includes the individual URLs and a wrapper for provenance. JSON was reformatted without changing the records. Some advisories also describe other ecosystems. Simulated updates exist only in tests.

## Refresh from OSV

Only the first command below goes online. It checks the same five public IDs in order and saves the result in `.chainpulse/live.duckdb`. The other commands read that file offline. Nothing falls back to the demo file.

```powershell
& $py -m chainpulse refresh --live
& $py -m chainpulse status --live
& $py -m chainpulse show GHSA-35jh-r3h4-6jhm --live
```

A live refresh rechecks every sample ID and writes only changed records. It does not discover new advisories. The live loader rejects redirects, non-200 responses, invalid records and decoded payloads over 2 MiB. Each network operation has a ten-second timeout. One writer may access a store at a time.

## Recover a failed run

The last successful run is the checkpoint. All five records must pass validation before the store publishes changes. If the second lookup fails, expect `checked=2`, `failed=1`, `unfinished=3` and zero inserted or updated rows. The command exits nonzero. Check status in the same mode and repeat the original refresh command after resolving the error. A retry starts with the first ID. A terminated process may leave an unfinished attempt with unknown counts. The next refresh marks it interrupted.

Status shows the latest attempt, the last successful refresh and the most recent unsuccessful attempt when present. Earlier attempts remain in the local runs table. If a database is locked or inaccessible the command cannot record a new attempt. Close other writers and retry.

## Verify offline

```powershell
& $py -m unittest discover -s tests -v
& $py -m unittest discover -s tests -p test_recovery.py -v
```

The recovery tests use temporary databases and simulated changes. Two advisories share a modification timestamp. A child process stops after reading the first change. The old snapshot survives. Retry produces two updates, three unchanged records and five total, identical in content to a clean run. Another test interrupts publication after database writes and before commit. No user database is modified.
