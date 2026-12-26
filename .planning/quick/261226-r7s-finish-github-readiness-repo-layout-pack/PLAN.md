---
quick_id: 261226-r7s
slug: finish-github-readiness-repo-layout-pack
date: 2026-12-26
status: in-progress
files_modified:
  - .gitignore
  - docs/research/v2/*
  - run.ps1
  - pyproject.toml
  - .env.example
  - LICENSE
  - CONTRIBUTING.md
  - SECURITY.md
  - README.md
  - .github/workflows/ci.yml
---

# Quick Task: Finish GitHub Readiness (Steps 2–5)

## Goal

Complete Steps 2–5 of preparing ChainPulse for GitHub upload with atomic commits and full test verification.

## Steps

1. **Step 2 (Layout & untracked files):** Ignore binary `docs/ChainPulse_Phase1_Guide.pdf`, commit `docs/research/v2/` and `run.ps1`.
2. **Step 3 (Packaging & config):** Add `pyproject.toml` (metadata + `chainpulse` CLI entry point) and `.env.example` (optional `GITHUB_TOKEN`).
3. **Step 4 (Docs & licensing):** Add `LICENSE` (MIT for code, data licenses attributed), `CONTRIBUTING.md`, `SECURITY.md`, and rewrite `README.md` into a clear GitHub-facing landing page.
4. **Step 5 (CI & verification):** Add `.github/workflows/ci.yml`, run `compileall` and the full `unittest` suite, update `SUMMARY.md` and `.planning/STATE.md`, and commit cleanly.
