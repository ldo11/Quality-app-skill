# Copy-Paste Prompt Examples

Use these prompts once `Quality-app-skill` is installed in `.agents/skills/` or `.claude/skills/`.

## Full End-to-End Orchestrator
```text
Apply Quality-app-skill to this repo. Follow steps 1-6 sequentially, mark any reverse-engineered requirements as inferred: true, keep the design review read-only, validate with quality.py, generate quality/traceability-matrix.html, and report exact counts and any blockers.
```

## 1. Requirement Management
```text
Use requirement-management to create quality/requirements.json for this repo. Extract atomic functional and NFR requirements with immutable REQ-### IDs, MoSCoW priorities, measurable Given/When/Then criteria, owner, source, and version. Flag reverse-engineered requirements with "inferred": true.
```

**Change-impact prompt:**
```text
Use requirement-management to update REQ-005 for the new PDF export requirement. Bump version, append change_log, list downstream depends_on requirements, and identify every stale TC-### in quality/test-cases.json.
```

## 2. ISTQB-Aligned Test Design
```text
Use istqb-test-design to generate quality/test-cases.json from quality/requirements.json. Cover all active requirements with zero orphans using risk-based prioritization and matching techniques (EP, BVA, decision table, state transition, use-case, pairwise, error guessing, exploratory charter). Populate req_versions and confirm quality.py validate passes.
```

## 3. Software Design Review (Read-Only)
```text
Use software-design-review to audit this repo in read-only mode across UI/UX, Database, Security (OWASP-aligned), and Integration checklists. Mark inapplicable domains N/A with reason. Write quality/design-review-report.md with severity, exact file:line evidence, impact, and minimal fix recommendations. Do not modify source code and never quote secret values.
```

## 4. Automation Test Implementation
```text
Use automation-test-implementation to detect this repo's stack and implement automated tests for all P0/P1 Must test cases in quality/test-cases.json. Tag every test with [REQ-###][TC-###], emit JUnit XML into quality/results/, avoid hard sleeps, and verify with quality.py validate quality.
```

## 5. Traceability Matrix HTML
```text
Use traceability-matrix to generate a deterministic, zero-CDN quality/traceability-matrix.html from quality/ and summarize coverage %, pass/fail/blocked/not-run counts, orphan requirements, orphan tests, and stale test cases.
```

## 6. CI/CD Test Execution
```text
Use ci-cd-test-execution to add a GitHub Actions workflow (or Azure Pipelines YAML) that executes tests with sharding, generates and uploads traceability-matrix.html with always(), enforces quality.py gates, uses minimal permissions, and includes PR gate + nightly schedule triggers. Parse-check the YAML before finishing.
```

## 7. Security Code Scanning (v1.1)
```text
Use security-code-scanning to run STRIDE threat modeling, available SAST/SCA/secret/container scanners (skip unavailable tools honestly), and manual CWE/OWASP auditing. Write redacted findings into quality/security-findings.json and quality/security-report.md, add [REQ-###][TC-###] regression tests for fixed Critical/High items, and verify quality.py validate and gates pass. Never quote secrets or scan unauthorized targets.
```

## 8. Performance & Load Testing (v1.1)
```text
Use performance-load-testing to model the workload, create a capped k6 smoke test (plus JMeter template if needed) with MAX_VUS/duration caps and abortOnFail targeting localhost or an explicitly authorized staging URL, record metrics in quality/perf-results.json, diagnose bottlenecks using the 7-layer playbook, and enforce quality.py gates.
```

## 9. Flaky Test Detection & Resolution (v1.1)
```text
Use flaky-test-management to run `quality.py flaky` across repeated JUnit XML runs, rank tests by flip rate and failure cluster, distinguish intermittent product bugs from test flakiness, apply deterministic fixes (no retry masking), or time-box quarantine with owner + issue + 14-day review-by.
```
