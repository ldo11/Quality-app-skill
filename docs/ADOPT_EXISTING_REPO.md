# Adopt Quality-app-skill in an Existing Repository

Follow this incremental checklist so adoption stays low-risk and immediately useful — without rewriting your codebase.

## 1. Install the Skills (1 minute)

```bash
python3 /path/to/Quality-app-skill/tools/install.py --dest .agents/skills
python3 /path/to/Quality-app-skill/tools/install.py --dest .agents/skills --check
```

*(Use `.claude/skills` if your agent reads Claude skill directories, or pass both via `--target all`.)*

## 2. Bootstrap `quality/` (2 minutes)

Create:
- `quality/requirements.json` — start with your **5–10 core `Must` behaviors** (reverse-engineered items marked `"inferred": true`).
- `quality/test-cases.json` — map at least 1 `TC-###` to each active `REQ-###`.
- `quality/quality-gates.json` — copy `.agents/skills/quality-app/templates/quality-gates.json` and start with realistic ratchet thresholds (e.g., `min_requirement_coverage_pct: 70`, `max_failed_tests: 0`, `fail_on_stale_tests: false`), then tighten over time.

## 3. Run Initial Validation

```bash
python3 .agents/skills/quality-app/scripts/quality.py validate quality --allow-orphans
```

Fix schema errors and broken `REQ-###` links first; then eliminate orphan requirements until strict `validate` exits `0`.

## 4. Tag Existing Tests Incrementally

You do **not** have to rename every test in one PR:
- **Playwright TS**: prepend `[REQ-001][TC-001] ` to test titles.
- **Pytest**: add `@pytest.mark.trace("REQ-001", "TC-001")` and copy `examples/automation/pytest/conftest.py`.
- **JUnit 5**: add `@DisplayName("[REQ-001][TC-001] ...")` and enable Surefire `usePhrasedTestCaseMethodName`.

Until every test in the suite carries tags, either emit traced tests into a dedicated `quality/results/` XML file or pass `--allow-orphans` during migration.

## 5. Run a Read-Only Design Review

Ask your agent: *"Run software-design-review on this repo (read-only) and write `quality/design-review-report.md`."*
Triage Critical/High findings into issues or scoped fix PRs before expanding E2E automation.

## 6. Wire CI Gates (Non-Blocking → Blocking)

1. Copy `.agents/skills/ci-cd-test-execution/templates/github-actions-quality.yml` to `.github/workflows/quality.yml` (or the Azure template to `azure-pipelines.yml`).
2. Keep `quality.py matrix` and artifact upload on `if: always()`.
3. Once your core `Must` suite passes reliably, make `quality.py gates quality` a required branch-protection check on `main`.
