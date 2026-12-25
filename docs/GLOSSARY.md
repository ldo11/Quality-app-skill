# Glossary

| Term | Definition |
|---|---|
| **Active Requirement** | Any requirement whose `status` is not `deprecated`. |
| **Active Test Case** | Any test case whose `automation_status` is not `deprecated`. |
| **BOLA / IDOR** | Broken Object Level Authorization / Insecure Direct Object Reference — accessing another user's or tenant's resource by modifying an identifier. |
| **BVA** | Boundary Value Analysis — testing exact edges (`min-1`, `min`, `max`, `max+1`) where off-by-one defects cluster. |
| **Design Coverage %** | Percentage of active requirements mapped to at least one active test case. |
| **EP** | Equivalence Partitioning — grouping inputs expected to behave identically and testing one representative per valid and invalid class. |
| **Flaky Test** | A test returning inconsistent pass/fail results on the exact same commit without code changes. |
| **GWT** | Given / When / Then structured acceptance criterion format. |
| **Inferred Requirement** | A requirement reverse-engineered from existing code/README rather than an explicit written specification (`"inferred": true`). |
| **MoSCoW** | Prioritization scheme: `Must`, `Should`, `Could`, `Wont`. |
| **NFR** | Non-Functional Requirement (performance, security, reliability, usability, accessibility, maintainability, compatibility, compliance). |
| **Orphan Requirement** | An active `REQ-###` with zero active mapped test cases. |
| **Orphan Test / Result** | A `TC-###` referencing a missing/deprecated `REQ-###`, or an execution result missing/unknown `[TC-###]` or carrying a mismatched `REQ-###`. |
| **Quarantined Test** | A flaky test temporarily excluded from PR pass-rate blocking (`automation_status: "quarantined"`) with a required `quarantine_reason` and tracked ceiling. |
| **Rollup Status** | Worst-case aggregated status of a requirement across its mapped active non-quarantined test cases (`fail` > `blocked` > `not-run` > `pass`). |
| **Stale Test** | An active test case whose `req_versions[REQ-###]` is older than the requirement's current `version`. |
| **TC Pass Rate %** | Percentage of active non-quarantined test cases whose latest aggregated result is `pass`. |
| **Verified Requirement %** | Percentage of active requirements whose rollup status is `pass`. |
| **Flip Rate %** | Number of outcome transitions (`pass↔fail`) divided by `(executed_runs - 1) × 100` across repeated runs of a test. |
| **Failure Cluster** | Normalized error message grouping across repeated failures (timestamps, UUIDs, large numbers redacted to placeholders). |
| **Baseline Finding** | Pre-existing acknowledged security finding (`status: "baseline"`) excluded from *new* Critical/High gates until resolved or reviewed. |
| **SARIF** | Static Analysis Results Interchange Format (2.1.0 JSON) emitted by Semgrep, CodeQL, Trivy, and gitleaks. |
| **STRIDE** | Lightweight threat modeling mnemonic: Spoofing, Tampering, Repudiation, Information Disclosure, Denial of Service, Elevation of Privilege. |
