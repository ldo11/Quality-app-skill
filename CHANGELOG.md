# Changelog

All notable changes to `Quality-app-skill` are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-12-25

### Added
- Orchestrator skill (`skills/quality-app/SKILL.md`) coordinating all 6 QA capabilities end-to-end with explicit quality gates.
- Six capability skills with worked examples, counter-examples, decision tables, and detailed references:
  - `requirement-management`
  - `istqb-test-design`
  - `software-design-review` (UI/UX, Database, Security, Integration checklists)
  - `automation-test-implementation` (Playwright, Pytest, JUnit 5 adapters + flaky quarantine policy)
  - `traceability-matrix`
  - `ci-cd-test-execution` (GitHub Actions + Azure Pipelines templates)
- JSON Schemas (`schemas/requirements.schema.json`, `schemas/test-cases.schema.json`, `schemas/quality-gates.schema.json`).
- Zero-dependency Python 3 stdlib CLI (`tools/quality.py`) supporting `validate`, `matrix`, and `gates` with JUnit XML and JSON result ingestion, stale-test detection, XSS-safe deterministic HTML output, and documented exit codes.
- Cross-platform installers (`tools/install.py` and `tools/install.ps1`) supporting `.agents/skills/`, `.claude/skills/`, and custom `--dest` paths with self-contained bundling of scripts, schemas, and templates.
- Runnable automation examples under `examples/automation/` (Playwright TypeScript, Pytest, JUnit 5) carrying `[REQ-###][TC-###]` traceability IDs.
- Synthetic demo app (`examples/demo-app/quality/`) with 12 requirements, 25 test cases, pass/fail/blocked/not-run results, and committed standalone HTML traceability matrix.
- Dogfooding suite (`quality/`) applying the skill pack to `Quality-app-skill` itself.
- Adoption documentation (`docs/WORKFLOW_GUIDE.md`, `docs/ADOPT_EXISTING_REPO.md`, `docs/QUALITY_GATES_GUIDE.md`, `docs/PROMPT_EXAMPLES.md`, `docs/FAQ.md`, `docs/GLOSSARY.md`) plus bilingual `README.md` and `README.vi.md`.
- GitHub Actions CI workflow (`.github/workflows/ci.yml`), issue templates, PR template, and comprehensive `unittest` suite.
