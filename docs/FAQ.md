# Frequently Asked Questions (FAQ)

### Does this skill pack require an MCP server or pip packages?
No. All skills are plain Markdown (`SKILL.md` + `references/` + `templates/`), and `tools/quality.py` / `tools/install.py` use only the Python 3 standard library.

### Does `istqb-test-design` include copyrighted ISTQB syllabus text or certify anyone?
No. It applies widely established black-box and experience-based test design techniques in original wording and never claims certification.

### Why is the HTML matrix a single file with no CDN links?
So it opens instantly offline, renders reliably inside strict-CSP CI artifact viewers, works in print/PDF export, and never breaks when an external CDN changes or goes down.

### Why does `examples/demo-app/quality` exit `2` on `quality.py gates`?
By design (Owner Decision Option A): the demo showcases all four execution states (`pass`, `fail`, `blocked`, `not-run`), a quarantined flaky test, and a stale test (`TC-012`). It has **zero orphans** so `validate` exits `0`. Full gate-pass verification runs on `quality/` (dogfooding) and `tests/fixtures/passing/`.

### How do I record a `blocked` test in JUnit XML?
JUnit XML has no native `<blocked>` tag. Emit a `<skipped>` element whose `type` or `message` contains the word `blocked` (case-insensitive), e.g., `pytest.skip("BLOCKED: awaiting sandbox credential")`. Optional JSON results under `results/*.json` also support `"status": "blocked"` directly.

### What happens when a requirement changes after tests are written?
Increment `version` in `requirements.json` and add a `change_log` entry. `quality.py` compares each active TC's `req_versions[REQ-###]` against the requirement's current `version` and flags mismatches as **stale**.

### Will `software-design-review` edit my production code automatically?
No. Default mode is strictly **read-only**. It writes findings with severity and `file:line` evidence to `quality/design-review-report.md` and waits unless you explicitly ask to implement fixes.

### Does this work on Windows?
Yes. Use `tools/install.ps1` (PowerShell wrapper around `tools/install.py`) and run `python tools/quality.py ...` normally.
