# Quality-app-skill

[![CI](https://github.com/ldo11/Quality-app-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/ldo11/Quality-app-skill/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/ldo11/Quality-app-skill)](https://github.com/ldo11/Quality-app-skill/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python: 3.10+ stdlib](https://img.shields.io/badge/Python-3.10%2B%20stdlib-3776ab.svg)](tools/quality.py)
[![Skills: 10](https://img.shields.io/badge/Skills-10%20agent--agnostic-1a7f37.svg)](#skill-pack-map)

**English** | [Tiếng Việt](README.vi.md)

An agent-agnostic QA skill pack (v1.1) that equips AI coding agents to raise software quality end-to-end — from structured requirements, ISTQB-aligned test design, design reviews, and **security code scanning** through tagged test automation, **performance/load testing**, **flaky test detection & resolution**, deterministic standalone HTML traceability matrices, and CI/CD quality gates.

Say one sentence to your agent once installed:

> **"Apply Quality-app-skill to this repo."**

---

## End-to-End Flow (v1.1)

```mermaid
flowchart LR
  R["1. Requirements<br/>(REQ-### + NFRs)"] --> T["2. ISTQB Test Design<br/>(TC-### JSON)"]
  R --> D["3. Design Review &<br/>Security Scan"]
  T --> A["4. Automation · Perf (k6/JMeter)<br/>· Flaky Detection"]
  D --> A
  A --> X["JUnit · SARIF<br/>k6 JSON · JTL CSV"]
  X --> M["5. HTML Matrix<br/>(zero-CDN, deterministic)"]
  M --> G["6. CI/CD Gates<br/>(Quality · Sec · CodeQL · Perf · Flaky)"]
```

Zero external runtime dependencies in `tools/quality.py` (Python 3 standard library only).

---

## Skill Pack Map (10 Skills)

| Skill | Purpose | Key Output |
|---|---|---|
| [`quality-app`](skills/quality-app/SKILL.md) | **Orchestrator** coordinating all 9 capabilities across 6 gated phases | Full `quality/` suite + CI |
| [`requirement-management`](skills/requirement-management/SKILL.md) | Immutable `REQ-###`, lifecycle, MoSCoW, GWT, security/perf NFRs, impact | `quality/requirements.json` |
| [`istqb-test-design`](skills/istqb-test-design/SKILL.md) | Risk-based `TC-###` using 8 black-box/experience-based techniques* | `quality/test-cases.json` |
| [`software-design-review`](skills/software-design-review/SKILL.md) | Read-only UI/UX, DB, security, & integration checklists | `quality/design-review-report.md` |
| [`security-code-scanning`](skills/security-code-scanning/SKILL.md) | STRIDE, Semgrep, CodeQL, SCA, gitleaks, Trivy, ZAP baseline, manual audit** | `quality/security-findings.json` |
| [`automation-test-implementation`](skills/automation-test-implementation/SKILL.md) | Stack detection + Playwright TS, Pytest, JUnit 5 adapters | Tagged `[REQ-###][TC-###]` tests |
| [`performance-load-testing`](skills/performance-load-testing/SKILL.md) | Workload modeling, k6 + JMeter templates, regression %, bottleneck playbook | `quality/perf-results.json` |
| [`flaky-test-management`](skills/flaky-test-management/SKILL.md) | Repeated JUnit flip-rate detection, clustering, 8-category taxonomy, quarantine*** | `quality/flaky-report.json` |
| [`traceability-matrix`](skills/traceability-matrix/SKILL.md) | Offline single-file HTML matrix (REQ/TC + Security + Perf + Flaky) | `quality/traceability-matrix.html` |
| [`ci-cd-test-execution`](skills/ci-cd-test-execution/SKILL.md) | 6 CI templates: Quality (GHA/Azure), Security, CodeQL, Perf, Flaky | `.github/workflows/*.yml` |

*\*Original wording aligned with established testing techniques; no copied ISTQB syllabus text or certification claims.*
*\*\*Honest limit: security scanning reduces risk and cannot guarantee finding every hole.*
*\*\*\*Honest limit: flaky detection requires repeated run history; a single green run proves nothing.*

---

## Install

```bash
git clone https://github.com/ldo11/Quality-app-skill.git
cd Quality-app-skill

python3 tools/install.py --target agents          # .agents/skills/
python3 tools/install.py --target claude          # .claude/skills/
python3 tools/install.py --target all             # both
python3 tools/install.py --dest /path/to/.agents/skills --check
```

**Windows (PowerShell):** `.\tools\install.ps1 -Target agents`

---

## 5-Minute Quickstart (v1.1)

```bash
# 1. Validate demo + v1.1 SARIF/k6/JTL fixture
python3 tools/quality.py validate examples/demo-app/quality
python3 tools/quality.py validate tests/fixtures/v11_valid
python3 tools/quality.py gates tests/fixtures/v11_valid

# 2. Detect & rank flaky tests across repeated JUnit XML runs
python3 tools/quality.py flaky examples/demo-app/quality/flaky-history --quality-dir examples/demo-app/quality

# 3. Run the local loopback demo server + k6 smoke (requires k6 installed)
python3 examples/demo-app/server.py --host 127.0.0.1 --port 8089 &
APP_BASE_URL=http://127.0.0.1:8089 VUS=5 k6 run examples/performance/k6/smoke.js

# 4. Regenerate deterministic zero-CDN HTML traceability matrices
python3 tools/quality.py matrix examples/demo-app/quality --out /tmp/demo-matrix.html
diff -u examples/demo-app/quality/traceability-matrix.html /tmp/demo-matrix.html

# 5. Run the dogfooded unit test suite (27 tests)
python3 -m unittest discover -s tests -v
```

---

## Documentation

- [Security Code Scanning Guide](docs/SECURITY_SCANNING_GUIDE.md)
- [Performance & Load Testing Guide](docs/PERFORMANCE_TESTING_GUIDE.md)
- [Flaky Test Detection Guide](docs/FLAKY_TEST_GUIDE.md)
- [Workflow Guide (End-to-End)](docs/WORKFLOW_GUIDE.md) · [Adopt in an Existing Repo](docs/ADOPT_EXISTING_REPO.md)
- [Quality Gates Guide](docs/QUALITY_GATES_GUIDE.md) · [Copy-Paste Prompt Examples](docs/PROMPT_EXAMPLES.md)
- [FAQ](docs/FAQ.md) · [Glossary](docs/GLOSSARY.md) · [Plans](docs/PLAN_V1_1.md)
- [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## Backlog (Out of Scope for v1.1)

- MCP server wrapper · GitLab CI & Jenkins templates · Mobile-native adapters · Hosted multi-repo dashboard

## License

MIT © 2026 [ldo11](LICENSE)
