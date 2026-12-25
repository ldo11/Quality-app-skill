# Quality-app-skill

[![CI](https://github.com/ldo11/Quality-app-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/ldo11/Quality-app-skill/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python: 3.10+ stdlib](https://img.shields.io/badge/Python-3.10%2B%20stdlib-3776ab.svg)](tools/quality.py)
[![Skills: 7](https://img.shields.io/badge/Skills-7%20agent--agnostic-1a7f37.svg)](#skill-pack-map)

**English** | [Tiếng Việt](README.vi.md)

An agent-agnostic QA skill pack that equips AI coding agents to raise software quality end-to-end — from structured requirements and ISTQB-aligned test design through read-only design reviews, tagged test automation, deterministic standalone HTML traceability matrices, and CI/CD quality gates.

Say one sentence to your agent once installed:

> **"Apply Quality-app-skill to this repo."**

---

## End-to-End Flow

```mermaid
flowchart LR
  R["1. Requirements<br/>(REQ-### JSON)"] --> T["2. ISTQB Test Design<br/>(TC-### JSON)"]
  R --> D["3. Design Review<br/>(UI/UX · DB · Sec · Int)"]
  T --> A["4. Test Automation<br/>(Playwright · Pytest · JUnit)"]
  D --> A
  A --> X["JUnit XML / JSON<br/>results/"]
  X --> M["5. HTML Matrix<br/>(zero-CDN, deterministic)"]
  M --> G["6. CI/CD Gates<br/>(Actions · Azure)"]
```

Every phase is gated by canonical JSON schemas and `tools/quality.py` (Python 3 standard library only — zero external runtime dependencies).

---

## Skill Pack Map

| Skill | Purpose | Key Output |
|---|---|---|
| [`quality-app`](skills/quality-app/SKILL.md) | **Orchestrator** routing steps 1–6 with phase gates | Full `quality/` suite + CI |
| [`requirement-management`](skills/requirement-management/SKILL.md) | Immutable `REQ-###`, lifecycle, MoSCoW, GWT, NFRs, versioning & impact | `quality/requirements.json` |
| [`istqb-test-design`](skills/istqb-test-design/SKILL.md) | Risk-based `TC-###` using 8 black-box/experience-based techniques* | `quality/test-cases.json` |
| [`software-design-review`](skills/software-design-review/SKILL.md) | Read-only UI/UX, DB, Security (OWASP-aligned), & Integration checklists | `quality/design-review-report.md` |
| [`automation-test-implementation`](skills/automation-test-implementation/SKILL.md) | Stack detection + Playwright TS, Pytest, JUnit 5 adapters + quarantine | Tagged `[REQ-###][TC-###]` tests |
| [`traceability-matrix`](skills/traceability-matrix/SKILL.md) | Standalone offline HTML matrix with coverage, orphans, stale flags | `quality/traceability-matrix.html` |
| [`ci-cd-test-execution`](skills/ci-cd-test-execution/SKILL.md) | GitHub Actions & Azure Pipelines templates (PR gate, nightly, OIDC) | `.github/workflows/quality.yml` |

*\*Aligns with established software-testing design techniques in original wording; does not copy copyrighted ISTQB syllabus text or claim certification.*

---

## Install

Clone once, then install into `.agents/skills/`, `.claude/skills/`, or any custom folder. The installer bundles `tools/quality.py`, `schemas/`, and `templates/` into `<dest>/quality-app/` so installed skills stay self-contained.

```bash
git clone https://github.com/ldo11/Quality-app-skill.git
cd Quality-app-skill

# Default: .agents/skills/ in current directory
python3 tools/install.py --target agents

# Or .claude/skills/
python3 tools/install.py --target claude

# Or both
python3 tools/install.py --target all

# Or any target project folder (safe by default; refuses overwrite without --force)
python3 tools/install.py --dest /path/to/your-repo/.agents/skills

# Preview or verify parity
python3 tools/install.py --dest /path/to/your-repo/.agents/skills --dry-run
python3 tools/install.py --dest /path/to/your-repo/.agents/skills --check
```

**Windows (PowerShell):**

```powershell
.\tools\install.ps1 -Target agents
.\tools\install.ps1 -Dest C:\path\to\your-repo\.agents\skills -Check
```

---

## 5-Minute Quickstart

Run these exact commands inside the cloned repo:

```bash
# 1. Validate the rich synthetic demo (12 REQs, 25 TCs, 0 orphans)
python3 tools/quality.py validate examples/demo-app/quality

# 2. See what a broken spec looks like (exits 1: orphan REQ, unknown REQ/TC, untagged result)
python3 tools/quality.py validate tests/fixtures/broken || true

# 3. Regenerate the standalone zero-CDN HTML traceability matrix (deterministic!)
python3 tools/quality.py matrix examples/demo-app/quality --out /tmp/demo-matrix.html
diff -u examples/demo-app/quality/traceability-matrix.html /tmp/demo-matrix.html

# 4. Enforce quality gates on the passing fixture (exits 0) vs demo with simulated fail/blocked/stale (exits 2)
python3 tools/quality.py gates tests/fixtures/passing
python3 tools/quality.py gates examples/demo-app/quality || true

# 5. Run the dogfooded unit test suite (verifies skills, tool edge cases, YAML templates, examples)
python3 -m unittest discover -s tests -v
```

Open `examples/demo-app/quality/traceability-matrix.html` or `quality/traceability-matrix.html` in any browser — no server or internet connection needed.

---

## Demo & Dogfooding

- **Synthetic Demo App** ([`examples/demo-app/quality/`](examples/demo-app/quality/)): 12 requirements (11 active + 1 deprecated) and 25 test cases covering `pass`, `fail`, `blocked`, `not-run`, 1 quarantined test, and 1 stale test — deliberately showcasing every badge and filter in [`traceability-matrix.html`](examples/demo-app/quality/traceability-matrix.html). (Zero orphans; `validate` exits `0`, `gates` exits `2`.)
- **Dogfooding on This Repo** ([`quality/`](quality/)): `Quality-app-skill` validates itself with real executed `unittest` JUnit XML (`quality/results/unittest-junit.xml`) and passes all 10 quality gates in CI.
- **Automation Examples** ([`examples/automation/`](examples/automation/)): syntactically valid [Playwright TS](examples/automation/playwright/), [Pytest](examples/automation/pytest/), and [JUnit 5](examples/automation/junit/) examples tagged with `[REQ-###][TC-###]`.

---

## Documentation

- [Workflow Guide (End-to-End 1–6)](docs/WORKFLOW_GUIDE.md)
- [Adopt in an Existing Repo](docs/ADOPT_EXISTING_REPO.md)
- [Quality Gates Guide](docs/QUALITY_GATES_GUIDE.md)
- [Copy-Paste Prompt Examples](docs/PROMPT_EXAMPLES.md)
- [FAQ](docs/FAQ.md)
- [Glossary](docs/GLOSSARY.md)
- [Implementation Plan](docs/PLAN.md)
- [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

---

## Out of Scope for v1 (Backlog)

- MCP server wrapper
- GitLab CI and Jenkins pipeline templates
- Mobile-native adapters (Appium, Espresso, XCUITest)
- Hosted multi-repo dashboard service

## License

MIT © 2026 [ldo11](LICENSE)
