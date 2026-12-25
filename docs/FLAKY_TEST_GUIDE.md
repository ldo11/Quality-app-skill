# Flaky Test Detection & Resolution Guide

`flaky-test-management` detects intermittent failures across repeated JUnit XML runs, ranks tests by flip rate, clusters failure signatures, and guides root-cause fixes without masking bugs via retries.

> **Honest Limitation**: Flaky detection requires **repeated run history** across unchanged commits. A single green run proves nothing.

## Quick Command

```bash
python3 tools/quality.py flaky examples/demo-app/quality/flaky-history \
  --quality-dir examples/demo-app/quality \
  --out /tmp/flaky-report.json
```

Output classifies every test as:
- `flaky` — observed **both** `pass` and `fail` on unchanged code (ranked descending by `flip_rate_pct`).
- `stable-fail` — failed on 100% of runs (`flips = 0`). Fix immediately; do **not** label flaky.
- `stable-pass` — passed on 100% of runs (`flips = 0`).
- `inconclusive` — only `skipped`/`blocked` results recorded.

## Worked Resolution Example (Demo Fixture)

In `examples/demo-app/quality/flaky-history/`:
- `[REQ-007][TC-017] concurrent_duplicate_post` flips across 4 runs (`2P/2F`, `3` flips, `100.0%` flip rate), clustered around `Database locked after <N>ms` → **Category 5: Parallel / Resource Contention** (SQLite file lock under concurrent writes).
- `[REQ-002][TC-007] block_cross_user_delete` fails `4/4` times (`0P/4F`, `0.0%` flip rate) → **`stable-fail` (real product BOLA defect)** — must NOT be quarantined as flaky!
- `[REQ-001][TC-001] create_task_valid` passes `4/4` times → `stable-pass`.

## Quarantine Rules

- Time-boxed (`review-by` max 14 days), with owner + linked issue + root-cause category.
- Tracked in `quality/test-cases.json` (`automation_status: "quarantined"`, `quarantine_reason`) and capped by `max_quarantined_tests`.
- Exit only after **10 consecutive green runs** (isolated + parallel) with the underlying fix merged.
- Nightly CI template: [`skills/ci-cd-test-execution/templates/flaky-detection.yml`](../skills/ci-cd-test-execution/templates/flaky-detection.yml).
