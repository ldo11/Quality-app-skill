# Security Code Scanning Guide

`security-code-scanning` pairs lightweight STRIDE threat modeling, automated scanners, manual CWE/OWASP auditing, and regression tests linked to `[REQ-###][TC-###]`.

> **Honest Limitation**: Automated scanning and manual review reduce risk significantly, but they **cannot** guarantee finding every vulnerability.

## Safety Boundaries (Hard Rules)

- **Authorized targets only**: run passive DAST (`zap-baseline.py`) exclusively against `http://127.0.0.1` or explicitly approved staging environments.
- **No production exploitation**: zero active fuzzing, exploit payloads, brute-force, or credential stuffing.
- **Zero raw secrets in reports**: always pass `--redact` to `gitleaks`. `tools/quality.py validate` enforces a built-in secret-pattern guard and exits `1` if a high-confidence secret pattern appears in `security-findings.json`.

## Default CI Templates

- **`.github/workflows/security.yml`**: runs `gitleaks` (redacted), Semgrep OSS (`p/owasp-top-ten`, `p/secrets`), Trivy FS/IaC (`HIGH,CRITICAL`), and includes commented passive ZAP baseline instructions for local/staging runs.
- **`.github/workflows/codeql.yml`** *(separate workflow per Owner Decision 2B)*: runs GitHub CodeQL `security-extended` queries with `security-events: write`.
- **`.github/dependabot.yml`**: weekly automated dependency update PRs (`skills/security-code-scanning/templates/dependabot.yml`).

## Gate Policy (Owner Decision 3A)

- Default `templates/quality-gates.json` blocks **new (`status: "open"`) Critical and High** findings (`max_new_critical_security: 0`, `max_new_high_security: 0`).
- **Medium** findings are advisory unless you explicitly set `max_open_medium_security`.
- Pre-existing debt uses `status: "baseline"` with a required `triage_reason` and recommended `review_by`.
- SARIF 2.1.0 files placed under `quality/results/*.sarif` are auto-ingested and deduplicated against `quality/security-findings.json` by `(source_tool, rule_id, file, line)`.
