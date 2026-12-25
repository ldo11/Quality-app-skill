# Changelog

All notable changes to `Quality-app-skill` are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.1.0] - 2026-12-25

### Added
- **New skill: `security-code-scanning`** with STRIDE threat modeling, automated scanner orchestration (Semgrep OSS, separate CodeQL workflow, Dependabot, `npm audit`/`pip-audit`/`dotnet list package --vulnerable`, redacted `gitleaks`, Trivy FS/IaC, passive OWASP ZAP baseline on local/staging only), manual CWE/OWASP audit checklist, false-positive/baseline triage, and `[REQ-###][TC-###]` regression test patterns.
- **New skill: `performance-load-testing`** with workload modeling, 6 test types (`smoke`, `load`, `stress`, `spike`, `soak`, `breakpoint`), runnable `k6` scripts with hard VU/duration caps + `abortOnFail`, Apache JMeter `.jmx` template, minimal loopback-only demo HTTP server (`examples/demo-app/server.py`), baseline regression %, environment-parity/cost warnings, and 7-layer bottleneck diagnosis playbook.
- **New skill: `flaky-test-management`** with 8-category root-cause taxonomy (explicitly distinguishing intermittent product bugs from test flakiness), systematic reproduction playbook, resolution patterns (good vs bad), time-boxed quarantine policy, and nightly repeat-run `flaky-detection.yml` template.
- **New `tools/quality.py` v1.1 capabilities** (Python 3 stdlib only):
  - `flaky` subcommand detecting, clustering, and ranking flaky tests across repeated JUnit XML runs.
  - Validation of `security-findings.json` (including built-in secret-pattern guard) and `perf-results.json`.
  - Auto-ingestion of SARIF 2.1.0 (with deduplication & secret-snippet redaction), k6 `--summary-export` JSON, and JMeter JTL CSV.
  - Unified zero-CDN HTML matrix panels for Security Findings, Performance Summary, and Flaky Test Detection.
  - Optional v1.1 quality gates (`max_new_critical_security: 0`, `max_new_high_security: 0`, optional Medium cap, `require_regression_tc_for_fixed_security`, perf latency/error/RPS/regression % gates, flaky count/rate gates).
- **New JSON Schemas**: `security-findings.schema.json`, `perf-results.schema.json`, `flaky-report.schema.json` (existing schemas updated to accept `"1.0" | "1.1"` for full backward compatibility).
- **New CI Templates**: `security.yml`, separate `codeql.yml`, `performance.yml`, and `flaky-detection.yml`.
- **New Guides & Templates**: `SECURITY_SCANNING_GUIDE.md`, `PERFORMANCE_TESTING_GUIDE.md`, `FLAKY_TEST_GUIDE.md`, `security-findings.json`, `perf-results.json`, `security-report.md`, `perf-test-plan.md`, `flaky-report.md`.
- **Demo & Dogfooding**: integrated security findings, measured local demo HTTP perf smoke (`510` reqs, `167.53` RPS, `7.18 ms` p95, `0.0%` err), seeded flaky history fixture, real `k6` smoke in GitHub Actions CI, and 24-test `unittest` suite.

## [1.0.0] - 2026-12-25

### Added
- Orchestrator skill (`skills/quality-app/SKILL.md`) coordinating all 6 initial QA capabilities end-to-end with explicit quality gates.
- Six capability skills (`requirement-management`, `istqb-test-design`, `software-design-review`, `automation-test-implementation`, `traceability-matrix`, `ci-cd-test-execution`) with worked examples, counter-examples, decision tables, and detailed references.
- JSON Schemas, zero-dependency Python 3 stdlib CLI (`tools/quality.py`), cross-platform installers (`tools/install.py` and `tools/install.ps1`), automation examples, synthetic demo app, dogfooding suite, bilingual EN/VI README, adoption docs, and GitHub Actions CI.
