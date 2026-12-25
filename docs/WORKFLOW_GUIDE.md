# End-to-End Workflow Guide (Steps 1–6)

This guide walks through how `quality-app` connects all six capabilities into a single repeatable quality loop.

## Step 1 — Requirement Management
- **Goal**: Capture testable, unambiguous requirements in `quality/requirements.json`.
- **Key actions**: assign immutable `REQ-###` IDs, classify `functional` vs `nfr` (with `nfr_category`), set MoSCoW priority, write Given/When/Then acceptance criteria (positive + negative for `Must`), record `owner`, `source`, `version`, and `depends_on`.
- **Reverse-engineering rule**: when specs do not exist, infer strictly from observable code/README behavior and set `"inferred": true`.
- **Exit gate**: passes `schemas/requirements.schema.json`.

## Step 2 — ISTQB-Aligned Test Design
- **Goal**: Derive risk-prioritized test cases in `quality/test-cases.json`.
- **Key actions**: pick the technique matching each requirement shape (EP, BVA, decision table, state transition, use-case, pairwise, error guessing, exploratory charter); record `req_versions` for stale detection; keep `unit`/`integration` dominant over slow E2E specs.
- **Exit gate**: `python3 <quality.py> validate quality` exits `0` with zero orphan active REQs and zero unknown `REQ-###` references.

## Step 3 — Software Design Review (Read-Only)
- **Goal**: Catch structural flaws before automating around broken behavior.
- **Key actions**: evaluate applicable checklists (`ui-ux`, `database`, `security`, `integration`), mark inapplicable domains `N/A` with reason, and emit `quality/design-review-report.md` citing severity + verified `file:line` evidence + concrete fix.
- **Safety rule**: never edit production code during review unless implementation is explicitly requested; never copy raw secrets into reports.
- **Exit gate**: zero unacknowledged Critical/High findings.

## Step 4 — Automation Test Implementation
- **Goal**: Automate high-value `TC-###` specs using the project's native stack.
- **Adapters**: Playwright TS (web E2E/API default), Pytest (`@pytest.mark.trace` + `conftest.py`), JUnit 5 (`@DisplayName` + Surefire display-name config).
- **Traceability rule**: emit `[REQ-###][TC-###]` in titles or JUnit `<properties>` so XML maps back automatically. Quarantine flaky tests with `quarantine_reason` rather than deleting assertions or adding sleeps.
- **Exit gate**: JUnit XML under `quality/results/` validates cleanly with zero untagged/unknown/mismatched results.

## Step 5 — Standalone Traceability Matrix HTML
- **Goal**: Produce an offline, deterministic, printable evidence report.
- **Command**:
  ```bash
  python3 <quality.py> matrix quality --out quality/traceability-matrix.html
  ```
- **What it shows**: active/total REQs, design coverage %, Must coverage %, verified REQ %, TC pass rate %, pass/fail/blocked/not-run counts, orphan REQs, orphan tests, stale TCs, interactive search/filters, and `@media print` styling.
- **Exit gate**: single file, zero CDN/external URLs, byte-identical across repeated runs without `--generated-at`.

## Step 6 — CI/CD Execution & Quality Gates
- **Goal**: Prevent regressions automatically on every PR and nightly.
- **Actions**: copy `github-actions-quality.yml` or `azure-pipelines-quality.yml`, configure sharding + test command, generate and upload `traceability-matrix.html` with `if: always()` / `condition: always()`, and enforce `python3 <quality.py> gates quality`.
- **Security hygiene**: minimal `permissions: { contents: read }`, OIDC/Workload Identity instead of static secrets, and no untrusted PR metadata interpolated into shell strings.
- **Exit gate**: YAML parses cleanly, CI green on `main`, and matrix artifact downloadable even on failing runs.
