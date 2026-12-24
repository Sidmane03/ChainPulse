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
