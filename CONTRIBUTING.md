# Contributing to ChainPulse

Contributions that keep ChainPulse local-first, readable, and easy to verify offline are welcome.

## Design principles

- **Zero recurring infrastructure:** Keep core workflows local with no paid APIs or required LLMs.
- **Minimal dependencies:** Prefer standard library and readable Python.
- **Public or authorized data only:** Keep project inputs local, preserve source attribution, and respect upstream terms.
- **Evidence first:** Preserve dated observations separately from source publication and collection dates.

## Local setup

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install -e .
```

## Verification

Before opening a pull request, run:

```powershell
python -m compileall -q chainpulse examples tests
python -m unittest discover -s tests -v
```

Include focused tests and, when behavior changes, a reproducible offline example.
Run `python -m examples.dashboard_demo` to check the three fictional scans without writing a database.
Keep runtime modules in `chainpulse/` so installed commands work outside the checkout.
Edit dependency pins in `requirements.txt`. The wheel reads them from that file.

## Pull requests

- Keep changes small and focused on one task.
- Never commit `.env` files, API tokens, or local `.chainpulse/` DuckDB databases.
- Update `README.md` or docs if CLI flags, storage layout, or user-facing behavior change.
