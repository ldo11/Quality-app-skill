# Implementation Plan — `ldo11/Quality-app-skill` v1.1.0

Status: Approved (owner decisions + third capability addendum recorded below).

## Owner Decisions

1. **Runnable HTTP demo target (`1A`)**: Add minimal stdlib Python HTTP server (`examples/demo-app/server.py`) serving `/api/health` and `/api/tasks` so `examples/performance/k6/smoke.js` runs for real locally and in CI.
2. **CodeQL template layout (`2B`)**: Provide a separate `skills/ci-cd-test-execution/templates/codeql.yml` alongside `security.yml`.
3. **Default Medium security gate (`3A`)**: Default `templates/quality-gates.json` fails only on new Critical/High (`max_new_critical_security: 0`, `max_new_high_security: 0`); Medium is advisory unless opted in.
4. **Phase 2 v1.1 rollout (`4A`)**: Push v1.1 commits onto the existing open `feat/quality-app-skill` PRs on active showcase repos (`enterprise-salesforce-etl-dotnet`, `ClientAccountServicesDemo`, `Playwright-Enterprise-Framework`) after re-checking remote state. Archived `ldo11/HappinessPath` and `ldo11/Hera`, plus portfolio-lane repos, remain strictly excluded.

## Three New Capabilities in v1.1.0

1. **`security-code-scanning`**: STRIDE threat modeling, SAST (Semgrep OSS rulesets + separate CodeQL workflow), dependency SCA (`npm audit`/`pip-audit`/`dotnet list package --vulnerable`), secret scanning (`gitleaks`), container/IaC scanning (`Trivy`), DAST baseline (OWASP ZAP passive on local/authorized staging only), deep manual vulnerability auditing (CWE + OWASP mapping), false-positive/baseline triage, regression tests with `[REQ-###][TC-###]`. Gate fails on new (`open`) Critical/High. Safety: authorized targets only, never exploit production, no credential stuffing/brute force, never quote discovered secrets.
2. **`performance-load-testing`**: Workload modeling, test types (load, stress, spike, soak, breakpoint), `k6` runnable examples + JMeter `.jmx` template, thresholds (p95/p99, error rate, throughput), small PR smoke vs full nightly/manual runs, environment-parity & cloud-cost warnings, baseline comparison / regression %, 7-layer bottleneck diagnosis playbook. Safety: hard VU/duration caps, `abortOnFail`, authorized targets only.
3. **`flaky-test-management`** *(owner addendum, folded into v1.1.0)*: Detect flaky tests from repeated JUnit XML runs via new stdlib CLI subcommand `tools/quality.py flaky` (per-test runs, pass/fail counts, flips, flip rate %, failure clustering, ranked report, deterministic pass/fail/flaky classification), root-cause taxonomy (8 categories incl. intermittent product bugs that must NOT be mislabeled flaky), reproduction playbook, resolution patterns with good/bad examples, time-boxed quarantine policy + budget gate + exit criteria, nightly/manual `flaky-detection.yml` template, traceability matrix panel.

## Milestones

- **M1**: `docs/PLAN_V1_1.md`, new JSON schemas (`security-findings`, `perf-results`, `flaky-report`), updated existing schemas (`schema_version` `1.0|1.1` + optional v1.1 gates), templates, upgraded `tools/quality.py` (secret-pattern guard, SARIF 2.1.0, k6 summary JSON, JMeter JTL CSV, `flaky` subcommand, HTML matrix panels, new gates), v1.1 valid/broken/flaky fixtures, expanded `unittest` suite.
- **M2**: `security-code-scanning` skill + 3 deep references + `dependabot.yml` + `gitleaks.toml` + `security.yml` + separate `codeql.yml`; update `software-design-review` & `requirement-management` NFR guidance.
- **M3**: `performance-load-testing` skill + 2 deep references + `examples/demo-app/server.py` + `examples/performance/{k6,jmeter}/` + `performance.yml`; `flaky-test-management` skill + 3 deep references + `flaky-detection.yml`; update `ci-cd-test-execution`.
- **M4**: Update `quality-app` orchestrator (10 skills total) & `traceability-matrix`; demo & dogfooding integration (`security-findings.json`, `perf-results.json`, `flaky-history/`, matrices); update `.github/workflows/ci.yml` (real gitleaks + k6 perf smoke against demo server + flaky CLI check).
- **M5**: New guides (`SECURITY_SCANNING_GUIDE.md`, `PERFORMANCE_TESTING_GUIDE.md`, `FLAKY_TEST_GUIDE.md`), updated `README.md`, `README.vi.md`, existing docs, `CHANGELOG.md`, adversarial self-review, fixes, CI green on `main`, tag & release `v1.1.0`.
- **Post-Release**: Phase 2 v1.1 continuation on the 3 active showcase PRs (`enterprise-salesforce-etl-dotnet#1`, `ClientAccountServicesDemo#1`, `Playwright-Enterprise-Framework#5`).

## Safety Boundaries & Honest Limitations

- Authorized targets only; never exploit or load-test production or third-party systems without explicit owner approval.
- Never quote discovered secrets in JSON, markdown, HTML, commits, or reports.
- Scanning reduces risk; it cannot guarantee finding every vulnerability.
- Flaky detection requires repeated run history; a single green run proves nothing.
