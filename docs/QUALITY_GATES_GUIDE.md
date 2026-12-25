# Quality Gates Guide

`tools/quality.py gates` turns quality policy into a deterministic CI check backed by `quality/quality-gates.json`.

## Exit Codes

| Code | Meaning | Typical Action |
|---|---|---|
| `0` | All validation checks and every configured gate passed | Allow merge / release |
| `1` | Schema, JSON/XML, duplicate ID, unknown ref, or orphan validation error | Fix spec/tagging issue before evaluating thresholds |
| `2` | Validation passed, but ≥1 gate threshold was breached | Triage failed/blocked/stale/coverage breaches |
| `3` | CLI usage error or missing directory/file | Fix command arguments or path |

## Threshold Reference

| Field | Range / Type | Default | Recommended Use |
|---|---|---|---|
| `min_requirement_coverage_pct` | `0..100` | `90` | % of active REQs mapped to ≥1 active TC |
| `min_must_coverage_pct` | `0..100` | `100` | % of active `Must` REQs mapped to ≥1 active TC |
| `min_pass_rate_pct` | `0..100` | `100` | % of active non-quarantined TCs passing |
| `max_failed_tests` | int ≥ 0 | `0` | Keep `0` on `main` |
| `max_blocked_tests` | int ≥ 0 | `0` | Raise temporarily only with documented external blocker |
| `max_orphan_requirements` | int ≥ 0 | `0` | Active REQs with zero active TCs |
| `max_orphan_tests` | int ≥ 0 | `0` | Untracked/unknown/mismatched test references |
| `max_quarantined_tests` | int ≥ 0 | `2` | Prevents silent buildup of ignored flaky tests |
| `fail_on_stale_tests` | boolean | `false` | Set `true` once team maintains `req_versions` consistently |
| `require_all_must_verified` | boolean | `true` | Ensures every active `Must` REQ rolls up to `pass` |

## Ratchet Presets

| Adoption Stage | `min_requirement_coverage_pct` | `min_pass_rate_pct` | `max_quarantined_tests` | `fail_on_stale_tests` |
|---|---|---|---|---|
| Legacy bootstrap | `60` | `90` | `5` | `false` |
| Growing team | `85` | `95` | `3` | `false` |
| Release-hardened (default/strict) | `95–100` | `100` | `0–2` | `true` |

## Important Behaviors

- **No short-circuiting**: `gates` evaluates and prints **every** configured threshold so teams see all breaches in one CI run.
- **Quarantined exclusion**: quarantined TCs do not penalize `tc_pass_rate_pct` or `max_failed_tests`, but are strictly capped by `max_quarantined_tests`.
- **Deprecated exclusion**: `deprecated` REQs and TCs are excluded from active coverage and pass-rate denominators.
- **Machine-readable output**: pass `--format json` to integrate with PR comment bots or release checklists.
