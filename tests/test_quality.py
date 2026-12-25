"""Unit tests for Quality-app-skill tools, skills, schemas, and templates."""

from __future__ import annotations

import json
import py_compile
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = ROOT / "tools"
QUALITY_PY = TOOLS_DIR / "quality.py"
INSTALL_PY = TOOLS_DIR / "install.py"
SKILLS_DIR = ROOT / "skills"
FIXTURES_DIR = ROOT / "tests" / "fixtures"

REQUIRED_SKILL_SECTIONS = (
    "## Inputs",
    "## Workflow",
    "## Outputs",
    "## Quality Gates",
    "## Anti-Patterns",
    "## Definition of Done",
)


def parse_frontmatter(text: str) -> dict[str, str]:
    match = re.match(r"^---\n(.*?)\n---\n", text, flags=re.DOTALL)
    if not match:
        return {}
    data: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        data[key.strip()] = value.strip().strip('"').strip("'")
    return data


def run_cli(script: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(script), *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


class TestSkillsAndLinks(unittest.TestCase):
    def test_all_skills_have_valid_frontmatter_sections_and_links(self) -> None:
        skill_dirs = sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir())
        self.assertGreaterEqual(len(skill_dirs), 2)
        for sdir in skill_dirs:
            skill_md = sdir / "SKILL.md"
            self.assertTrue(skill_md.is_file(), f"Missing {skill_md}")
            text = skill_md.read_text(encoding="utf-8")
            fm = parse_frontmatter(text)
            self.assertEqual(fm.get("name"), sdir.name, f"Frontmatter name mismatch in {skill_md}")
            desc = fm.get("description", "")
            self.assertGreaterEqual(len(desc), 40, f"Description too short in {skill_md}")
            self.assertIn("Use when", desc, f"Missing trigger phrase 'Use when' in {skill_md}")
            for section in REQUIRED_SKILL_SECTIONS:
                self.assertIn(section, text, f"Missing section {section!r} in {skill_md}")
            self.assertIn("Counter-Example", text, f"Missing worked counter-example in {skill_md}")
            for link in re.findall(r"\[[^\]]+\]\(([^)#]+)\)", text):
                if link.startswith(("http://", "https://", "mailto:")):
                    continue
                target = (sdir / link).resolve()
                self.assertTrue(target.exists(), f"Broken link {link!r} in {skill_md}")


class TestValidateCLI(unittest.TestCase):
    def test_validate_valid_fixture_passes(self) -> None:
        res = run_cli(QUALITY_PY, "validate", str(FIXTURES_DIR / "valid"))
        self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)
        self.assertIn("[PASS]", res.stdout)

    def test_validate_valid_fixture_json_format(self) -> None:
        res = run_cli(QUALITY_PY, "validate", str(FIXTURES_DIR / "valid"), "--format", "json")
        self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)
        payload = json.loads(res.stdout)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["requirements_count"], 2)
        self.assertEqual(payload["test_cases_count"], 2)

    def test_validate_broken_fixture_fails_with_orphans(self) -> None:
        res = run_cli(QUALITY_PY, "validate", str(FIXTURES_DIR / "broken"))
        self.assertEqual(res.returncode, 1, msg=res.stdout + res.stderr)
        self.assertIn("REQ-002", res.stdout)
        self.assertIn("REQ-999", res.stdout)

    def test_validate_missing_dir_exits_3(self) -> None:
        res = run_cli(QUALITY_PY, "validate", str(FIXTURES_DIR / "does-not-exist"))
        self.assertEqual(res.returncode, 3, msg=res.stdout + res.stderr)

    def test_help_flag_works_on_root_and_subcommands(self) -> None:
        for args in (("--help",), ("validate", "--help"), ("matrix", "--help"), ("gates", "--help")):
            res = run_cli(QUALITY_PY, *args)
            self.assertEqual(res.returncode, 0, msg=f"Failed for {args}: {res.stderr}")


class TestInstallCLI(unittest.TestCase):
    def test_install_check_and_refuse_overwrite(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "skills"
            res = run_cli(INSTALL_PY, "--dest", str(dest))
            self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)

            bundled_script = dest / "quality-app" / "scripts" / "quality.py"
            self.assertTrue(bundled_script.is_file())
            self.assertTrue((dest / "quality-app" / "schemas" / "requirements.schema.json").is_file())
            self.assertTrue((dest / "quality-app" / "templates" / "quality-gates.json").is_file())

            chk = run_cli(INSTALL_PY, "--dest", str(dest), "--check")
            self.assertEqual(chk.returncode, 0, msg=chk.stdout + chk.stderr)

            run_bundled = run_cli(bundled_script, "validate", str(FIXTURES_DIR / "valid"))
            self.assertEqual(run_bundled.returncode, 0, msg=run_bundled.stdout + run_bundled.stderr)

            refuse = run_cli(INSTALL_PY, "--dest", str(dest))
            self.assertNotEqual(refuse.returncode, 0)
            self.assertIn("--force", refuse.stderr)

            force_res = run_cli(INSTALL_PY, "--dest", str(dest), "--force")
            self.assertEqual(force_res.returncode, 0, msg=force_res.stdout + force_res.stderr)


class TestTemplatesAndExamples(unittest.TestCase):
    def test_ci_yaml_templates_parse_and_reference_matrix_and_gates(self) -> None:
        templates_dir = SKILLS_DIR / "ci-cd-test-execution" / "templates"
        yaml_files = sorted(templates_dir.glob("*.yml"))
        self.assertEqual(len(yaml_files), 2)
        ruby = shutil.which("ruby")
        for yf in yaml_files:
            content = yf.read_text(encoding="utf-8")
            self.assertIn("traceability-matrix.html", content, f"Missing matrix artifact in {yf}")
            self.assertIn("quality.py", content, f"Missing quality.py reference in {yf}")
            self.assertRegex(content, r'(?:quality\.py|RESOLVED_SCRIPT|outputs\.script).*?\bgates\b', msg=f"Missing gates step in {yf}")
            self.assertIn("always()", content, f"Missing always() condition in {yf}")
            if ruby:
                proc = subprocess.run(
                    [ruby, "-ryaml", "-e", "YAML.safe_load(File.read(ARGV[0]))", str(yf)],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(proc.returncode, 0, msg=f"Invalid YAML {yf}: {proc.stderr}")

    def test_automation_examples_valid_and_tagged(self) -> None:
        auto_dir = ROOT / "examples" / "automation"
        for py_file in (auto_dir / "pytest" / "conftest.py", auto_dir / "pytest" / "test_taskboard.py"):
            py_compile.compile(str(py_file), doraise=True)
        pytest_src = (auto_dir / "pytest" / "test_taskboard.py").read_text(encoding="utf-8")
        self.assertIn('@pytest.mark.trace("REQ-001", "TC-001")', pytest_src)

        pw_src = (auto_dir / "playwright" / "taskboard.spec.ts").read_text(encoding="utf-8")
        self.assertRegex(pw_src, r"\[REQ-\d{3,}\]\[TC-\d{3,}\]")
        json.loads((auto_dir / "playwright" / "package.json").read_text(encoding="utf-8"))

        java_src = (auto_dir / "junit" / "TaskBoardTest.java").read_text(encoding="utf-8")
        self.assertRegex(java_src, r"\[REQ-\d{3,}\]\[TC-\d{3,}\]")
        ET.parse(auto_dir / "junit" / "pom.xml")


if __name__ == "__main__":
    unittest.main()
