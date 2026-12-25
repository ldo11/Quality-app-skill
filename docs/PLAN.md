# Implementation Plan — `ldo11/Quality-app-skill`

Status: Approved (owner decisions recorded below).

## Owner Decisions (Section f)

1. **Committed demo matrix (`examples/demo-app/quality`)**: **Option A** — include `pass`, `fail`, `blocked`, and `not-run` states so the committed demo HTML visibly showcases every status badge and filter (`validate` exits `0`, `gates` exits `2` on the demo; CI verifies `gates` exit `0` on `tests/fixtures/passing` and dogfooding `quality/`). Orphans exist only in `tests/fixtures/broken/`.
2. **MIT `LICENSE` copyright holder**: `ldo11`.
3. **Local repo directory & GitHub account**: dedicated local directory for `Quality-app-skill`, PUBLIC repo under `ldo11/Quality-app-skill`.
4. **GitHub description & topics**:
   - Description: `Agent-agnostic QA skill pack: requirements, ISTQB test design, design reviews, test automation, HTML traceability matrix, and CI/CD gates.`
   - Topics: `ai-agents`, `agent-skills`, `qa`, `istqb`, `traceability-matrix`, `playwright`, `pytest`, `junit`, `ci-cd`, `software-quality`.

## Production-Grade Addendum

1. **Depth per skill**: every `SKILL.md` includes worked examples AND counter-examples (good vs bad), decision tables where choices exist, and detailed `references/` checklists sufficient for any agent to produce senior-QA-quality output.
2. **Dogfooding + rich demo**: repo root includes `quality/` applying the skill pack to `Quality-app-skill` itself; `examples/demo-app/quality/` contains 12 requirements and 25 test cases covering `pass`/`fail`/`blocked`/`not-run` (0 orphans).
3. **Tool robustness**: `tools/quality.py` handles malformed JSON, duplicate IDs, unknown REQ/TC references, JUnit XML variants (`<skipped>`, `<error>`, `<failure>`, `<properties>`), XSS-safe HTML escaping, deterministic sorted output, documented exit codes (`0`/`1`/`2`/`3`), and `--help` on every subcommand.
4. **Runnable automation examples**: `examples/automation/` provides syntactically valid Playwright TypeScript, Pytest, and JUnit 5 examples using `[REQ-###][TC-###]` IDs.
5. **Adoption docs**: `docs/` adds workflow guide, existing-repo adoption guide, quality-gates guide, copy-paste prompt examples, FAQ, and glossary. README includes Mermaid diagram, badges, install options, and working 5-minute quickstart (mirrored in `README.vi.md`).
6. **Repo hygiene**: `CONTRIBUTING.md`, `CHANGELOG.md`, issue & PR templates, `tools/install.ps1` alongside `tools/install.py`, CI validating SKILL.md frontmatter, JSON schemas, YAML templates, and internal markdown links.
7. **Self-review & release**: adversarial self-review pass after M5, fixes applied, full suite & CI green, tag and publish GitHub release `v1.0.0`.

## (a) Gaps, Risks & Concrete Fixes

| # | Gap / Risk | Fix |
|---|---|---|
| 1 | Installed skills lose access to `tools/quality.py`, `schemas/`, `templates/` once copied into `.agents/skills/` or `.claude/skills/`. | Keep single source of truth at repo root; `tools/install.py` and `tools/install.ps1` bundle `quality.py` into `<dest>/quality-app/scripts/quality.py` and `schemas/` + `templates/` into `<dest>/quality-app/{schemas,templates}/`. `quality.py` resolves `schemas/` relative to `__file__` (bundled layout first, then repo layout). |
| 2 | Python stdlib has no JSON Schema engine. | Author Draft 2020-12 schemas in `schemas/` and implement a compact stdlib schema checker inside `tools/quality.py` reading `schemas/*.schema.json` directly (`type`, `required`, `properties`, `additionalProperties`, `enum`, `pattern`, `minLength`, `minItems`, `minimum`, `maximum`, `items`, `uniqueItems`, `$defs`/`$ref`), layered with cross-file semantic checks. |
| 3 | Pytest & JUnit 5 cannot put `[REQ-###][TC-###]` directly in raw method identifiers. | `quality.py` extracts `[REQ-###]`/`[TC-###]` from `<testcase name>`, `classname`, `<properties><property>`, and parent `<testsuite name>`. Adapters document Playwright titles, Pytest `@pytest.mark.trace` + `conftest.py` property emission, and JUnit 5 `@DisplayName`. |
| 4 | `validate` vs `matrix` vs `gates` semantics can conflict on demo vs broken fixtures. | `validate` enforces schema + uniqueness + integrity + zero orphans (exit `1`; `--allow-orphans` downgrades orphans to warnings). `matrix` renders regardless of pass/fail/orphans. `gates` enforces thresholds (exit `2`). Orphans live only in `tests/fixtures/broken/`. |
| 5 | Wall-clock timestamps break HTML determinism; unescaped failure traces allow markup injection. | Omit wall-clock timestamp unless `--generated-at` is passed. Sort all entities/files deterministically. Render rows server-side with `html.escape(..., quote=True)`. Inline vanilla JS only filters DOM rows via `data-*` attributes. |
| 6 | Multi-run / sharded JUnit XML aggregation & `blocked` representation. | Ingest all `*.xml` and `*.json` in `results/` sorted by path. Map `<skipped>` containing `blocked` in `type`/`message` to `blocked`, others to `not-run`. Aggregate duplicates using worst-case precedence: `fail` > `blocked` > `not-run` > `pass`. |
| 7 | Change-impact analysis & flaky quarantine need machine-readable fields. | `version` + `depends_on` on requirements; `req_versions` + `automation_status: "quarantined"` + `quarantine_reason` on test cases. Flag stale TCs when `REQ.version > TC.req_versions[req_id]`. |
| 8 | YAML validation without runtime dependencies in `tools/`. | Keep `tools/` 100% stdlib. Verify YAML templates via Ruby's built-in `Psych` (`ruby -ryaml`) in local verification and CI. |
| 9 | CI hiding artifacts on failed runs & security hygiene. | Run matrix generation + upload with `if: always()` / `condition: always()`, pin minimal `permissions: { contents: read }`, demonstrate OIDC without static secrets, avoid shell interpolation of untrusted metadata. |
| 10 | Installer clobbering edits & `SKILL.md` link drift. | Refuse overwrite unless `--force`, support `--dry-run` and `--check`, exclude `__pycache__`/`.DS_Store`. Unit tests check all `SKILL.md` frontmatter, required sections, and relative links. |

## (b) Milestones

- **M1**: Skeleton, hygiene templates, `docs/PLAN.md`, JSON schemas, `quality-app` orchestrator, `requirement-management` skill, `tools/quality.py` (`validate`), `tools/install.py` + `tools/install.ps1`, valid/broken fixtures, initial `unittest` suite.
- **M2**: `istqb-test-design` skill + deep techniques reference, `software-design-review` skill + 4 checklists (`ui-ux`, `database`, `security`, `integration`), templates (`test-case.md`, `design-review-report.md`).
- **M3**: `automation-test-implementation` skill + 3 adapters + flaky quarantine policy, runnable `examples/automation/{playwright,pytest,junit}/`, `ci-cd-test-execution` skill + GitHub Actions & Azure Pipelines YAML templates.
- **M4**: `traceability-matrix` skill, `tools/quality.py` (`matrix` + `gates`), rich `examples/demo-app/quality/` (12 REQs, 25 TCs), dogfooding `quality/`, `tests/fixtures/passing/`, `tests/fixtures/broken/results/junit.xml`, extensive `unittest` suite, `.github/workflows/ci.yml`.
- **M5**: Full `README.md` + `README.vi.md`, adoption docs (`WORKFLOW_GUIDE.md`, `ADOPT_EXISTING_REPO.md`, `QUALITY_GATES_GUIDE.md`, `PROMPT_EXAMPLES.md`, `FAQ.md`, `GLOSSARY.md`), GitHub description + topics.
- **Post-M5**: Adversarial self-review pass, fix findings, verify CI green, tag & publish release `v1.0.0`.

## (c) Out of Scope for v1 (Backlog)

- MCP server wrapper
- GitLab CI and Jenkins templates
- Mobile-native automation adapters (Appium, Espresso, XCUITest)
- Hosted multi-repo dashboard service
