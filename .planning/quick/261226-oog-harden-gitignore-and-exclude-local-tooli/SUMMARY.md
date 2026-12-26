---
quick_id: 261226-oog
slug: harden-gitignore-and-exclude-local-tooli
date: 2026-12-26
status: complete
files_modified:
  - .gitignore
  - .gitattributes
---

# Summary: Harden .gitignore and Exclude Local Tooling & Secrets

## What Changed

- Expanded [.gitignore](../../../.gitignore) from 7 lines to cover local ChainPulse DuckDB stores, virtual environments, Python caches/build/coverage artifacts, secrets and local env files (keeping `!.env.example`), local AI/agent tooling (`.agent/`, `.codex/`, `.claude/`, `.cursor/`, `.gemini/`), editors/IDEs, OS junk, and logs/temp files.
- Added [.gitattributes](../../../.gitattributes) to normalize text files to LF (keeping CRLF for `.ps1`/`.bat`/`.cmd` and marking binaries such as `.duckdb`, `.pdf`, `.zip`, `.gz`, `.whl`, and images).

## Verification

- `git check-ignore -v` confirmed `.agent/`, `.codex/`, `.ruff_cache/`, `.venv/`, `.chainpulse/`, `foo.duckdb`, `foo.duckdb.wal`, `.env`, `.env.local`, `test.pem`, `.vscode/`, `.DS_Store`, and `debug.log` are ignored.
- `git check-ignore -v` confirmed `.env.example`, `chainpulse/`, `examples/`, `tests/`, `README.md`, `requirements.txt`, `.planning/`, `docs/`, and `run.ps1` are not ignored.
- `git status -sb` dropped from 844 untracked files (831 in `.agent/` and `.codex/`) to just the intentional pending items (`docs/`, `run.ps1`, and this task's files).

## Notes

- Left `docs/`, `run.ps1`, `.planning/` tracked status, `AGENTS.md`, `README.md`, packaging, `LICENSE`, and CI for subsequent GitHub-readiness steps.
