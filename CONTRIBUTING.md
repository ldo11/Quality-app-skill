# Contributing to Quality-app-skill

Thanks for helping improve this skill pack. Contributions should keep skills concise, executable, evidence-based, and free of third-party runtime dependencies inside `tools/`.

## Core Principles

1. **Zero external runtime dependencies in `tools/`**: Python 3 standard library only.
2. **No copied copyrighted text**: Align to ISTQB techniques and OWASP guidance using original wording and concrete worked examples. Never claim ISTQB certification.
3. **Shortest sufficient design**: Put focused execution steps in `SKILL.md` and deep checklists, adapters, or worked examples in `references/`.
4. **No secrets or real product data**: All examples and fixtures must use synthetic data only.
5. **Every line changes agent behavior**: Prefer concrete decision tables, worked examples, and counter-examples over generic advice.

## Local Verification

Run these checks before opening a pull request:

```bash
python3 -m unittest discover -s tests -v
python3 tools/quality.py validate tests/fixtures/valid
python3 tools/quality.py validate examples/demo-app/quality
python3 tools/quality.py validate quality
```

If you modify `skills/`, verify installation into a temporary directory:

```bash
TMP=$(mktemp -d)
python3 tools/install.py --dest "$TMP"
python3 tools/install.py --dest "$TMP" --check
rm -rf "$TMP"
```

## Editing Skills

Every `skills/<name>/SKILL.md` must include:

- YAML frontmatter with `name` matching the directory name and a trigger-rich `description` (what it does + when to trigger).
- Required sections: Inputs, Workflow, Outputs, Quality Gates, Anti-Patterns, Definition of Done.
- Worked example AND counter-example (good vs bad).
- Valid relative links to any `references/` or `templates/` files.

## Pull Request Checklist

- Scoped commit(s) with clear messages.
- Unit tests added or updated for any `tools/quality.py` or `tools/install.py` change.
- Schema changes keep `schemas/*.schema.json` and `tools/quality.py` in sync.
- Generated demo matrix (`examples/demo-app/quality/traceability-matrix.html`) and dogfooding matrix (`quality/traceability-matrix.html`) regenerated if inputs changed.
- No secrets, tokens, absolute local paths, or PII introduced.
