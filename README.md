# ChainPulse

Check versions recorded in an npm v3 lockfile against a local OSV catalog. Each finding links to the source and shows why the version matched. A match establishes what the lockfile records. It cannot establish runtime reachability or compromise.

## Run locally

From the repository root with Python 3.12 in PowerShell, install the dependencies once.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$py = ".\.venv\Scripts\python.exe"
```

Existing installations should repeat the pip install command to pick up the SemVer comparator. In a new terminal set `$py` again or use the interpreter path directly.

## Check a project

Try the offline example first. It uses the five bundled records and a synthetic lockfile. Expect four package versions and three findings. The report explicitly labels coverage as incomplete.

```powershell
& $py -m chainpulse scan examples/package-lock.json --demo
```

For current npm coverage, refresh the public [OSV npm archive](https://storage.googleapis.com/osv-vulnerabilities/npm/all.zip), then run a local scan. Replace the example path with your authorized project's lockfile.

```powershell
& $py -m chainpulse npm-refresh
& $py -m chainpulse scan examples/package-lock.json
& $py -m chainpulse scan examples/package-lock.json --project example --json
```

Only `npm-refresh` contacts OSV in this workflow. It checks the saved ETag and rebuilds the catalog when the snapshot changes. The initial archive was about 226 MB. Allow a few GB of free disk space while rebuilding. An existing download can be used with `npm-refresh --archive path/to/all.zip`. Use a complete, trusted npm export. A valid subset would replace the entire catalog. Failed imports retain the previous catalog. Withdrawn and absent records no longer contribute to active findings.

### Interpreting results

- The report groups matches by package, recorded version and explicit advisory aliases. Related IDs alone never merge. Inspect the listed versions or SemVer events and individual source URLs. A fix for one advisory may still leave other matches.
- ChainPulse checks exact SemVer versions in `packages`, including nested, scoped, development and optional entries. A package's explicit name takes precedence over its installation alias. Entries without a resolved URL are assumed to be registry packages. Only public npm and Yarn registry hosts are recognized when a URL is present.
- Links, local or Git sources, unrecognized registry hosts, unsupported versions and unresolved range evidence generate warnings. OSV explicit lists and SEMVER ranges are supported. A zero count with gaps requires further review. Refresh timestamps describe the local copy, which can become stale.
- Scan runs do not install dependencies, execute package code or upload project files. Exit 0 means a report was generated, even with findings or coverage gaps. Input or storage failure returns nonzero. Check `incomplete` in JSON before interpreting results.

### Local history

Each scan appends a JSON snapshot to the `scans` table in `.chainpulse/history.duckdb`. It includes the absolute input path, observation time, project identifier and type, catalog metadata, package versions, dependency paths, skipped entries and findings. Registry URLs from the input are omitted. Keep reports private. Use a consistent `--project` value across directory moves. Otherwise the project ID derives from the lockfile's parent directory.

The replaceable catalog is `.chainpulse/npm.duckdb`. All local databases are ignored by Git. Run from the repository root to reuse the same stores. The data comes from [OSV and its upstream contributors](https://google.github.io/osv.dev/data/). Consult their respective licenses before redistributing records.

## Phase 1 sample importer

The following commands operate on the original five-record stores independently of the npm catalog.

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
