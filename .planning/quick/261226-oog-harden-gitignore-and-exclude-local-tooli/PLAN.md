---
quick_id: 261226-oog
slug: harden-gitignore-and-exclude-local-tooli
date: 2026-12-26
status: in-progress
files_modified:
  - .gitignore
  - .gitattributes
---

# Quick Task: Harden .gitignore and Exclude Local Tooling & Secrets

## Goal

Establish a clean GitHub-ready ignore and line-ending baseline (Step 1 of GitHub upload prep) without altering application code, `README.md`, `docs/`, or `run.ps1`.

## Tasks

1. Expand `.gitignore` to ignore local AI/agent directories (`.agent/`, `.codex/`, etc.), Python caches/build/coverage outputs, virtualenvs, secrets/env files, editor/OS junk, and logs/temp files while preserving all existing ChainPulse DuckDB ignore rules and allowing `!.env.example`.
2. Add `.gitattributes` to enforce consistent LF line endings across platforms (CRLF for Windows scripts `.ps1`/`.bat`/`.cmd`, binary flags for media/archives/DuckDB).
3. Verify `git check-ignore` and `git status` confirm `.agent/` and `.codex/` are hidden while tracked source, tests, examples, planning files, `docs/`, and `run.ps1` remain visible.
4. Record completion in `SUMMARY.md` and `.planning/STATE.md`, then commit atomically.
