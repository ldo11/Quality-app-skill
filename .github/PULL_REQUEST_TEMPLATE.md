## Summary
Describe what changed and why.

## Linked Requirements / Test Cases
List any affected `[REQ-###]` and `[TC-###]` IDs (for dogfooded changes under `quality/`).

## Checklist
- [ ] `python3 -m unittest discover -s tests -v` passes
- [ ] `python3 tools/quality.py validate examples/demo-app/quality` passes
- [ ] `python3 tools/quality.py validate quality` passes
- [ ] No secrets, tokens, PII, or hardcoded local paths added
- [ ] Skills remain concise with deep material in `references/`
- [ ] Docs/examples updated if behavior or schemas changed
