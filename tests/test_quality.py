"""Comprehensive unit tests for Quality-app-skill tools, skills, schemas, and templates.

Run normally:
    python3 -m unittest discover -s tests -v

Run and emit real JUnit XML for dogfooding quality/results/unittest-junit.xml:
    python3 tests/test_quality.py --junit-out quality/results/unittest-junit.xml
"""

from __future__ import annotations

import argparse
import json
import py_compile
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = ROOT / "tools"
QUALITY_PY = TOOLS_DIR / "quality.py"
INSTALL_PY = TOOLS_DIR / "install.py"
SKILLS_DIR = ROOT / "skills"
FIXTURES_DIR = ROOT / "tests" / "fixtures"
DEMO_DIR = ROOT / "examples" / "demo-app" / "quality"

sys.path.insert(0, str(TOOLS_DIR))
import quality as qmod  # noqa: E402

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


def trace(req_id: str, tc_id: str):
    """Decorator attaching dogfooding REQ/TC identifiers for JUnit XML emission."""

    def decorator(fn):
        fn._trace = (req_id, tc_id)
        return fn

    return decorator


class TestSkillsAndLinks(unittest.TestCase):
    @trace("REQ-001", "TC-001")
    def test_all_skills_have_valid_frontmatter_sections_and_links(self) -> None:
        skill_dirs = sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir())
        self.assertEqual(len(skill_dirs), 10, f"Expected 10 skills, found {[p.name for p in skill_dirs]}")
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

    @trace("REQ-002", "TC-002")
    def test_validate_valid_fixture_json_format(self) -> None:
        res = run_cli(QUALITY_PY, "validate", str(FIXTURES_DIR / "valid"), "--format", "json")
        self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)
        payload = json.loads(res.stdout)
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["requirements_count"], 2)
        self.assertEqual(payload["test_cases_count"], 2)

    @trace("REQ-002", "TC-004")
    def test_validate_broken_fixture_fails_with_orphans(self) -> None:
        res = run_cli(QUALITY_PY, "validate", str(FIXTURES_DIR / "broken"))
        self.assertEqual(res.returncode, 1, msg=res.stdout + res.stderr)
        self.assertIn("REQ-002", res.stdout)
        self.assertIn("REQ-999", res.stdout)
        self.assertIn("untagged", res.stdout)

    def test_validate_demo_app_passes_with_zero_orphans(self) -> None:
        res = run_cli(QUALITY_PY, "validate", str(DEMO_DIR), "--format", "json")
        self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)
        data = json.loads(res.stdout)
        self.assertTrue(data["ok"])
        self.assertEqual(data["orphan_requirements"], [])
        self.assertEqual(data["orphan_tests"], [])
        self.assertEqual(data["stale_test_cases"], ["TC-012"])
        self.assertEqual(data["metrics"]["active_requirements"], 11)
        self.assertEqual(data["metrics"]["total_requirements"], 12)
        self.assertEqual(data["metrics"]["total_test_cases"], 25)
        self.assertGreater(data["metrics"]["failed_tests"], 0)
        self.assertGreater(data["metrics"]["blocked_tests"], 0)
        self.assertGreater(data["metrics"]["not_run_tests"], 0)

    def test_validate_missing_dir_exits_3(self) -> None:
        res = run_cli(QUALITY_PY, "validate", str(FIXTURES_DIR / "does-not-exist"))
        self.assertEqual(res.returncode, 3, msg=res.stdout + res.stderr)

    @trace("REQ-006", "TC-011")
    def test_help_flag_works_on_root_and_subcommands(self) -> None:
        for args in (("--help",), ("validate", "--help"), ("matrix", "--help"), ("gates", "--help"), ("flaky", "--help")):
            res = run_cli(QUALITY_PY, *args)
            self.assertEqual(res.returncode, 0, msg=f"Failed for {args}: {res.stderr}")
        missing = run_cli(QUALITY_PY, "validate", str(FIXTURES_DIR / "missing-dir"))
        self.assertEqual(missing.returncode, 3)


class TestEdgeCases(unittest.TestCase):
    @trace("REQ-002", "TC-003")
    def test_malformed_json_and_duplicate_ids_and_conditional_fields(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            qdir = Path(tmp)
            # 1. Malformed JSON
            (qdir / "requirements.json").write_text("{bad json", encoding="utf-8")
            (qdir / "test-cases.json").write_text('{"schema_version":"1.0","test_cases":[]}', encoding="utf-8")
            res = run_cli(QUALITY_PY, "validate", str(qdir))
            self.assertEqual(res.returncode, 1)
            self.assertIn("malformed JSON", res.stdout)

            # 2. Duplicate IDs + missing nfr_category + self depends_on + missing quarantine_reason
            req_payload = {
                "schema_version": "1.0",
                "project": "EdgeApp",
                "requirements": [
                    {
                        "id": "REQ-001",
                        "title": "NFR without category",
                        "type": "nfr",
                        "description": "Missing required nfr_category field.",
                        "status": "approved",
                        "priority": "Must",
                        "acceptance_criteria": [{"given": "g1a", "when": "w1a", "then": "t1a"}],
                        "owner": "qa",
                        "source": "spec",
                        "version": 1,
                        "depends_on": ["REQ-001"],
                    },
                    {
                        "id": "REQ-001",
                        "title": "Duplicate ID requirement",
                        "type": "functional",
                        "description": "Shares REQ-001 ID which must fail.",
                        "status": "approved",
                        "priority": "Should",
                        "acceptance_criteria": [{"given": "g1a", "when": "w1a", "then": "t1a"}],
                        "owner": "qa",
                        "source": "spec",
                        "version": 1,
                    },
                ],
            }
            tc_payload = {
                "schema_version": "1.0",
                "test_cases": [
                    {
                        "id": "TC-001",
                        "title": "Quarantined without reason",
                        "req_ids": ["REQ-001"],
                        "level": "unit",
                        "test_type": "functional",
                        "technique": "error-guessing",
                        "risk_priority": "P0",
                        "automation_status": "quarantined",
                        "steps": ["Run test"],
                        "expected_result": "Fails validation without quarantine_reason",
                    },
                    {
                        "id": "TC-001",
                        "title": "Duplicate TC ID",
                        "req_ids": ["REQ-001"],
                        "level": "unit",
                        "test_type": "functional",
                        "technique": "error-guessing",
                        "risk_priority": "P1",
                        "automation_status": "automated",
                        "steps": ["Run test"],
                        "expected_result": "Fails duplicate check",
                    },
                ],
            }
            (qdir / "requirements.json").write_text(json.dumps(req_payload), encoding="utf-8")
            (qdir / "test-cases.json").write_text(json.dumps(tc_payload), encoding="utf-8")
            res = run_cli(QUALITY_PY, "validate", str(qdir))
            self.assertEqual(res.returncode, 1)
            self.assertIn("duplicate requirement ID 'REQ-001'", res.stdout)
            self.assertIn("missing 'nfr_category'", res.stdout)
            self.assertIn("cannot list itself in depends_on", res.stdout)
            self.assertIn("duplicate test case ID 'TC-001'", res.stdout)
            self.assertIn("missing 'quarantine_reason'", res.stdout)

    @trace("REQ-002", "TC-005")
    def test_stale_test_detection_and_allow_orphans(self) -> None:
        res_strict = run_cli(QUALITY_PY, "validate", str(FIXTURES_DIR / "broken"), "--format", "json")
        self.assertEqual(res_strict.returncode, 1)
        res_allow = run_cli(QUALITY_PY, "validate", str(FIXTURES_DIR / "broken"), "--allow-orphans", "--format", "json")
        # Unknown REQ-999 in test-cases.json is still a hard schema/integrity error,
        # while orphan REQ-002 and untagged JUnit become warnings.
        payload = json.loads(res_allow.stdout)
        self.assertTrue(any("ORPHAN REQUIREMENT: REQ-002" in w for w in payload["warnings"]))
        self.assertTrue(any("ORPHAN TEST RESULT" in w for w in payload["warnings"]))

        demo_res = run_cli(QUALITY_PY, "validate", str(DEMO_DIR), "--format", "json")
        demo_payload = json.loads(demo_res.stdout)
        self.assertIn("TC-012", demo_payload["stale_test_cases"])

    @trace("REQ-003", "TC-006")
    def test_junit_variants_and_worst_case_aggregation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rdir = Path(tmp) / "results"
            rdir.mkdir()
            (rdir / "a.xml").write_text(
                """<?xml version="1.0"?>
<testsuite name="[REQ-001] suite-level-tag">
  <testcase classname="c" name="[TC-001] row 1" time="0.10" />
  <testcase classname="c" name="[TC-001] row 2" time="0.20">
    <error message="boom error">Traceback</error>
  </testcase>
  <testcase classname="c" name="prop_blocked" time="0.00">
    <properties>
      <property name="req_ids" value="REQ-002" />
      <property name="tc_id" value="TC-002" />
    </properties>
    <skipped type="Skip" message="Blocked by sandbox" />
  </testcase>
  <testcase classname="c" name="[REQ-003][TC-003] plain skip" time="0.00">
    <skipped message="Manual only" />
  </testcase>
</testsuite>""",
                encoding="utf-8",
            )
            records, errs = qmod.ingest_results(rdir)
            self.assertEqual(errs, [])
            self.assertEqual(len(records), 4)
            self.assertEqual(records[0]["req_ids"], ["REQ-001"])
            self.assertEqual(records[0]["status"], "pass")
            self.assertEqual(records[1]["status"], "fail")
            self.assertEqual(records[2]["tc_ids"], ["TC-002"])
            self.assertEqual(records[2]["status"], "blocked")
            self.assertEqual(records[3]["status"], "not-run")

            # Verify malformed XML is reported cleanly
            (rdir / "bad.xml").write_text("<testsuite><unclosed>", encoding="utf-8")
            _, errs2 = qmod.ingest_results(rdir)
            self.assertTrue(any("malformed JUnit XML" in e for e in errs2))

            # Verify worst-case aggregation for TC-001 (pass + fail -> fail)
            qdir = Path(tmp)
            (qdir / "requirements.json").write_text(
                json.dumps(
                    {
                        "schema_version": "1.0",
                        "project": "AggTest",
                        "requirements": [
                            {
                                "id": f"REQ-00{i}",
                                "title": f"Requirement number {i}",
                                "type": "functional",
                                "description": f"Valid requirement description {i}.",
                                "status": "approved",
                                "priority": "Must",
                                "acceptance_criteria": [{"given": "aaa", "when": "bbb", "then": "ccc"}],
                                "owner": "qa",
                                "source": "spec",
                                "version": 1,
                            }
                            for i in (1, 2, 3)
                        ],
                    }
                ),
                encoding="utf-8",
            )
            (qdir / "test-cases.json").write_text(
                json.dumps(
                    {
                        "schema_version": "1.0",
                        "test_cases": [
                            {
                                "id": f"TC-00{i}",
                                "title": f"Test case number {i}",
                                "req_ids": [f"REQ-00{i}"],
                                "level": "unit",
                                "test_type": "functional",
                                "technique": "equivalence-partitioning",
                                "risk_priority": "P0",
                                "automation_status": "automated",
                                "steps": ["Execute step"],
                                "expected_result": "Expected outcome",
                            }
                            for i in (1, 2, 3)
                        ],
                    }
                ),
                encoding="utf-8",
            )
            (rdir / "bad.xml").unlink()
            analysis = qmod._load_and_analyze(qdir, results_dir=rdir)
            self.assertEqual(analysis["tc_results"]["TC-001"]["status"], "fail")
            self.assertEqual(analysis["tc_results"]["TC-001"]["runs"], 2)
            self.assertEqual(analysis["tc_results"]["TC-002"]["status"], "blocked")
            self.assertEqual(analysis["tc_results"]["TC-003"]["status"], "not-run")

    @trace("REQ-003", "TC-007")
    def test_json_results_ingestion_and_validation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rdir = Path(tmp)
            (rdir / "ok.json").write_text(
                json.dumps(
                    {
                        "schema_version": "1.0",
                        "results": [
                            {"tc_id": "TC-001", "req_ids": ["REQ-001"], "status": "blocked", "duration_ms": 50, "message": "waiting"}
                        ],
                    }
                ),
                encoding="utf-8",
            )
            (rdir / "invalid.json").write_text(
                json.dumps({"schema_version": "1.0", "results": [{"tc_id": "TC-001", "status": "bogus"}]}),
                encoding="utf-8",
            )
            records, errs = qmod.ingest_results(rdir)
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0]["status"], "blocked")
            self.assertTrue(any("not in" in e for e in errs))

    def test_deprecated_req_targeted_by_active_tc_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            qdir = Path(tmp)
            (qdir / "requirements.json").write_text(
                json.dumps(
                    {
                        "schema_version": "1.0",
                        "project": "DepTest",
                        "requirements": [
                            {
                                "id": "REQ-001",
                                "title": "Deprecated requirement",
                                "type": "functional",
                                "description": "Old behavior removed from product.",
                                "status": "deprecated",
                                "priority": "Wont",
                                "acceptance_criteria": [{"given": "old", "when": "called", "then": "removed"}],
                                "owner": "qa",
                                "source": "spec",
                                "version": 1,
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            (qdir / "test-cases.json").write_text(
                json.dumps(
                    {
                        "schema_version": "1.0",
                        "test_cases": [
                            {
                                "id": "TC-001",
                                "title": "Still active test targeting deprecated REQ",
                                "req_ids": ["REQ-001"],
                                "level": "unit",
                                "test_type": "functional",
                                "technique": "use-case",
                                "risk_priority": "P2",
                                "automation_status": "automated",
                                "steps": ["Call endpoint"],
                                "expected_result": "Should be deprecated",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            res = run_cli(QUALITY_PY, "validate", str(qdir))
            self.assertEqual(res.returncode, 1)
            self.assertIn("deprecated requirement 'REQ-001'", res.stdout)

    def test_invalid_utf8_and_req_tag_mismatch_reported_cleanly(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            qdir = Path(tmp)
            (qdir / "requirements.json").write_bytes(b"\xff\xfeinvalid-utf8")
            (qdir / "test-cases.json").write_text('{"schema_version":"1.0","test_cases":[]}', encoding="utf-8")
            res = run_cli(QUALITY_PY, "validate", str(qdir))
            self.assertEqual(res.returncode, 1)
            self.assertIn("unable to read UTF-8 file", res.stdout)

        with tempfile.TemporaryDirectory() as tmp:
            qdir = Path(tmp)
            rdir = qdir / "results"
            rdir.mkdir()
            shutil.copy(FIXTURES_DIR / "valid" / "requirements.json", qdir / "requirements.json")
            shutil.copy(FIXTURES_DIR / "valid" / "test-cases.json", qdir / "test-cases.json")
            (rdir / "mismatch.xml").write_text(
                '<testsuite name="m"><testcase classname="c" name="[REQ-002][TC-001] wrong req tag" time="0.01" /></testsuite>',
                encoding="utf-8",
            )
            res = run_cli(QUALITY_PY, "validate", str(qdir))
            self.assertEqual(res.returncode, 1)
            self.assertIn("tagged REQ-002", res.stdout)


class TestMatrixAndGates(unittest.TestCase):
    @trace("REQ-004", "TC-008")
    def test_matrix_is_deterministic_and_zero_cdn(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out1 = Path(tmp) / "m1.html"
            out2 = Path(tmp) / "m2.html"
            r1 = run_cli(QUALITY_PY, "matrix", str(DEMO_DIR), "--out", str(out1))
            r2 = run_cli(QUALITY_PY, "matrix", str(DEMO_DIR), "--out", str(out2))
            self.assertEqual(r1.returncode, 0, msg=r1.stderr)
            self.assertEqual(r2.returncode, 0, msg=r2.stderr)
            html1 = out1.read_text(encoding="utf-8")
            html2 = out2.read_text(encoding="utf-8")
            self.assertEqual(html1, html2, "Matrix HTML output must be deterministic")
            self.assertIsNone(re.search(r"https?://|cdn\.", html1), "Matrix must not reference external URLs or CDNs")
            for status in ("pass", "fail", "blocked", "not-run"):
                self.assertIn(f"status-{status}", html1)
            self.assertIn("@media print", html1)

    @trace("REQ-005", "TC-009")
    def test_matrix_escapes_html_injection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "broken.html"
            res = run_cli(QUALITY_PY, "matrix", str(FIXTURES_DIR / "broken"), "--out", str(out))
            self.assertEqual(res.returncode, 0, msg=res.stderr)
            content = out.read_text(encoding="utf-8")
            self.assertNotIn("<script>alert(1)</script>", content)
            self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", content)

    @trace("REQ-006", "TC-010")
    def test_gates_pass_and_fail_exit_codes(self) -> None:
        ok_res = run_cli(QUALITY_PY, "gates", str(FIXTURES_DIR / "passing"), "--format", "json")
        self.assertEqual(ok_res.returncode, 0, msg=ok_res.stdout + ok_res.stderr)
        self.assertTrue(json.loads(ok_res.stdout)["ok"])

        demo_res = run_cli(QUALITY_PY, "gates", str(DEMO_DIR), "--format", "json")
        self.assertEqual(demo_res.returncode, 2, msg=demo_res.stdout + demo_res.stderr)
        demo_payload = json.loads(demo_res.stdout)
        self.assertFalse(demo_payload["ok"])
        failed_gates = {c["gate"] for c in demo_payload["checks"] if not c["passed"]}
        self.assertTrue(
            {"max_failed_tests", "max_blocked_tests", "fail_on_stale_tests", "require_all_must_verified", "max_new_high_security"}
            <= failed_gates
        )


class TestInstallCLI(unittest.TestCase):
    @trace("REQ-007", "TC-012")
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
    @trace("REQ-008", "TC-013")
    def test_ci_yaml_templates_parse_and_reference_matrix_and_gates(self) -> None:
        templates_dir = SKILLS_DIR / "ci-cd-test-execution" / "templates"
        yaml_files = sorted(templates_dir.glob("*.yml"))
        self.assertEqual(len(yaml_files), 6, f"Expected 6 CI templates, found {[p.name for p in yaml_files]}")
        ruby = shutil.which("ruby")
        for yf in yaml_files:
            content = yf.read_text(encoding="utf-8")
            if yf.name in {"github-actions-quality.yml", "azure-pipelines-quality.yml", "security.yml", "performance.yml"}:
                self.assertIn("traceability-matrix.html", content, f"Missing matrix artifact in {yf}")
                self.assertIn("quality.py", content, f"Missing quality.py reference in {yf}")
                self.assertRegex(content, r"(?:quality\.py|RESOLVED_SCRIPT|outputs\.script).*?\bgates\b", msg=f"Missing gates step in {yf}")
                self.assertIn("always()", content, f"Missing always() condition in {yf}")
            if yf.name == "flaky-detection.yml":
                self.assertIn("traceability-matrix.html", content, f"Missing matrix artifact in {yf}")
                self.assertNotIn("run-0$i.xml", content, f"Lexicographical sort bug in {yf}")
                self.assertIn("%02d", content)
            if yf.name == "performance.yml":
                self.assertNotIn("examples/demo-app/quality", content, f"Hardcoded demo path in reusable template {yf}")
            if ruby:
                proc = subprocess.run(
                    [ruby, "-ryaml", "-e", "YAML.safe_load(File.read(ARGV[0]))", str(yf)],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(proc.returncode, 0, msg=f"Invalid YAML {yf}: {proc.stderr}")

    @trace("REQ-008", "TC-014")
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


class TestV11Capabilities(unittest.TestCase):
    @trace("REQ-009", "TC-016")
    def test_v11_valid_sarif_k6_jtl_and_gates(self) -> None:
        v11 = FIXTURES_DIR / "v11_valid"
        val_res = run_cli(QUALITY_PY, "validate", str(v11), "--format", "json")
        self.assertEqual(val_res.returncode, 0, msg=val_res.stdout + val_res.stderr)
        vdata = json.loads(val_res.stdout)
        self.assertEqual(vdata["metrics"]["security_findings_total"], 2)  # SARIF deduped against SEC-002
        self.assertEqual(vdata["metrics"]["perf_runs_total"], 3)  # canonical + k6 JSON + JTL CSV

        gate_res = run_cli(QUALITY_PY, "gates", str(v11), "--format", "json")
        self.assertEqual(gate_res.returncode, 0, msg=gate_res.stdout + gate_res.stderr)
        self.assertTrue(json.loads(gate_res.stdout)["ok"])

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "v11.html"
            mres = run_cli(QUALITY_PY, "matrix", str(v11), "--out", str(out))
            self.assertEqual(mres.returncode, 0, msg=mres.stderr)
            doc = out.read_text(encoding="utf-8")
            self.assertIn("Security Findings", doc)
            self.assertIn("Performance &amp; Load Summary", doc)
            self.assertIsNone(re.search(r"https?://|cdn\.", doc))

    @trace("REQ-009", "TC-015")
    def test_security_secret_guard_and_open_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            qdir = Path(tmp)
            shutil.copy(FIXTURES_DIR / "v11_valid" / "requirements.json", qdir / "requirements.json")
            shutil.copy(FIXTURES_DIR / "v11_valid" / "test-cases.json", qdir / "test-cases.json")
            shutil.copy(FIXTURES_DIR / "v11_valid" / "quality-gates.json", qdir / "quality-gates.json")
            shutil.copytree(FIXTURES_DIR / "v11_valid" / "results", qdir / "results")
            # Construct fake secret pattern dynamically so source repo stays clean of scanner matches.
            fake_tok = "ghp_" + ("A" * 24)
            (qdir / "security-findings.json").write_text(
                json.dumps(
                    {
                        "schema_version": "1.1",
                        "project": "SecretGuard",
                        "findings": [
                            {
                                "id": "SEC-001",
                                "title": "Leak test",
                                "severity": "critical",
                                "source_tool": "gitleaks",
                                "cwe": "CWE-798",
                                "owasp": "A07:2021",
                                "file": "cfg.py",
                                "evidence": f"raw {fake_tok}",
                                "exploitability": "high",
                                "remediation": "Rotate and redact.",
                                "status": "open",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            vres = run_cli(QUALITY_PY, "validate", str(qdir))
            self.assertEqual(vres.returncode, 1)
            self.assertIn("unredacted secret pattern", vres.stdout)

            # Now redact and verify open Critical blocks quality gates with exit 2.
            sec_data = json.loads((qdir / "security-findings.json").read_text(encoding="utf-8"))
            sec_data["findings"][0]["evidence"] = "[REDACTED secret finding]"
            (qdir / "security-findings.json").write_text(json.dumps(sec_data), encoding="utf-8")
            gres = run_cli(QUALITY_PY, "gates", str(qdir), "--format", "json")
            self.assertEqual(gres.returncode, 2)
            failed = {c["gate"] for c in json.loads(gres.stdout)["checks"] if not c["passed"]}
            self.assertIn("max_new_critical_security", failed)

    @trace("REQ-010", "TC-017")
    def test_perf_threshold_and_regression_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            qdir = Path(tmp)
            shutil.copy(FIXTURES_DIR / "v11_valid" / "requirements.json", qdir / "requirements.json")
            shutil.copy(FIXTURES_DIR / "v11_valid" / "test-cases.json", qdir / "test-cases.json")
            shutil.copy(FIXTURES_DIR / "v11_valid" / "quality-gates.json", qdir / "quality-gates.json")
            shutil.copytree(FIXTURES_DIR / "v11_valid" / "results", qdir / "results")
            shutil.copy(FIXTURES_DIR / "v11_broken" / "perf-results.json", qdir / "perf-results.json")
            gres = run_cli(QUALITY_PY, "gates", str(qdir), "--format", "json")
            self.assertEqual(gres.returncode, 2)
            failed = {c["gate"] for c in json.loads(gres.stdout)["checks"] if not c["passed"]}
            self.assertTrue(
                {"fail_on_perf_threshold_breach", "max_perf_p95_ms", "max_perf_error_rate_pct", "max_perf_latency_regression_pct"} <= failed
            )

    @trace("REQ-011", "TC-018")
    def test_flaky_cli_ranks_and_clusters(self) -> None:
        res = run_cli(QUALITY_PY, "flaky", str(FIXTURES_DIR / "flaky_history"), "--format", "json")
        self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)
        data = json.loads(res.stdout)
        self.assertEqual(data["runs_analyzed"], 4)
        self.assertEqual(data["summary"]["flaky_count"], 2)
        self.assertEqual(data["summary"]["stable_pass_count"], 1)
        self.assertEqual(data["summary"]["stable_fail_count"], 1)
        self.assertEqual(data["tests"][0]["verdict"], "flaky")
        self.assertIn("flaky_checkout_toast", data["tests"][0]["test_key"])
        self.assertEqual(data["tests"][0]["flip_rate_pct"], 100.0)
        self.assertEqual(data["tests"][0]["failure_clusters"][0]["count"], 2)

    @trace("REQ-008", "TC-019")
    def test_v11_templates_and_demo_server_valid(self) -> None:
        py_compile.compile(str(ROOT / "examples" / "demo-app" / "server.py"), doraise=True)
        tomllib.loads((SKILLS_DIR / "security-code-scanning" / "templates" / "gitleaks.toml").read_text(encoding="utf-8"))
        jmx_path = ROOT / "examples" / "performance" / "jmeter" / "taskboard-smoke.jmx"
        ET.parse(jmx_path)
        jmx_text = jmx_path.read_text(encoding="utf-8")
        self.assertIn("__groovy(Math.max", jmx_text)
        self.assertIn("/api/tasks?limit=20", jmx_text)
        dep_yml = SKILLS_DIR / "security-code-scanning" / "templates" / "dependabot.yml"
        ruby = shutil.which("ruby")
        if ruby:
            p = subprocess.run([ruby, "-ryaml", "-e", "YAML.safe_load(File.read(ARGV[0]))", str(dep_yml)], capture_output=True, text=True, check=False)
            self.assertEqual(p.returncode, 0, msg=p.stderr)
        for k6_name in ("smoke.js", "load.js"):
            k6_src = (ROOT / "examples" / "performance" / "k6" / k6_name).read_text(encoding="utf-8")
            self.assertIn("MAX_VUS", k6_src)
            self.assertIn("MAX_DURATION_S", k6_src)
            self.assertIn("abortOnFail", k6_src)
            self.assertIn("ALLOW_AUTHORIZED_TARGET", k6_src)

    def test_default_security_gates_enforced_when_omitted_from_v10_gates_config(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            qdir = Path(tmp)
            shutil.copy(FIXTURES_DIR / "passing" / "requirements.json", qdir / "requirements.json")
            shutil.copy(FIXTURES_DIR / "passing" / "test-cases.json", qdir / "test-cases.json")
            shutil.copy(FIXTURES_DIR / "passing" / "quality-gates.json", qdir / "quality-gates.json")
            shutil.copytree(FIXTURES_DIR / "passing" / "results", qdir / "results")
            (qdir / "security-findings.json").write_text(
                json.dumps(
                    {
                        "schema_version": "1.1",
                        "project": "DefaultSecGate",
                        "findings": [
                            {
                                "id": "SEC-001",
                                "title": "Open high finding with v1.0 gates file",
                                "severity": "high",
                                "source_tool": "manual",
                                "cwe": "CWE-79",
                                "owasp": "A03:2021",
                                "file": "app.py",
                                "evidence": "Unescaped HTML interpolation.",
                                "exploitability": "high",
                                "remediation": "Escape HTML output.",
                                "status": "open",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            gres = run_cli(QUALITY_PY, "gates", str(qdir), "--format", "json")
            self.assertEqual(gres.returncode, 2, msg=gres.stdout + gres.stderr)
            failed = {c["gate"] for c in json.loads(gres.stdout)["checks"] if not c["passed"]}
            self.assertIn("max_new_high_security", failed)

    def test_sarif_secret_redacts_title_and_snippet_and_sorts_by_severity(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            qdir = Path(tmp)
            shutil.copy(FIXTURES_DIR / "passing" / "requirements.json", qdir / "requirements.json")
            shutil.copy(FIXTURES_DIR / "passing" / "test-cases.json", qdir / "test-cases.json")
            shutil.copytree(FIXTURES_DIR / "passing" / "results", qdir / "results")
            fake_tok = "ghp_" + ("B" * 24)
            # 1. Semgrep (not in SECRET_TOOLS) emitting a secret in message + snippet without CWE tag
            (qdir / "results" / "semgrep-secret.sarif").write_text(
                json.dumps(
                    {
                        "version": "2.1.0",
                        "runs": [
                            {
                                "tool": {"driver": {"name": "Semgrep", "rules": [{"id": "generic.token.leak"}]}},
                                "results": [
                                    {
                                        "ruleId": "generic.token.leak",
                                        "level": "error",
                                        "message": {"text": f"Detected token {fake_tok} in config"},
                                        "locations": [
                                            {
                                                "physicalLocation": {
                                                    "artifactLocation": {"uri": "config.py"},
                                                    "region": {"startLine": 7, "snippet": {"text": f"TOKEN='{fake_tok}'"}},
                                                }
                                            }
                                        ],
                                    }
                                ],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            (qdir / "security-findings.json").write_text(
                json.dumps(
                    {
                        "schema_version": "1.1",
                        "project": "SortAndRedact",
                        "findings": [
                            {
                                "id": "SEC-001",
                                "title": "Info item",
                                "severity": "info",
                                "source_tool": "manual",
                                "cwe": "CWE-16",
                                "owasp": "A05:2021",
                                "file": "a.py",
                                "evidence": "Informational note.",
                                "exploitability": "low",
                                "remediation": "No fix required.",
                                "status": "baseline",
                                "triage_reason": "Informational baseline note.",
                            },
                            {
                                "id": "SEC-002",
                                "title": "Medium item",
                                "severity": "medium",
                                "source_tool": "manual",
                                "cwe": "CWE-770",
                                "owasp": "A04:2021",
                                "file": "b.py",
                                "evidence": "Missing rate limit.",
                                "exploitability": "medium",
                                "remediation": "Add rate limiting.",
                                "status": "baseline",
                                "triage_reason": "Scheduled for next sprint.",
                            },
                        ],
                    }
                ),
                encoding="utf-8",
            )
            analysis = qmod._load_and_analyze(qdir)
            self.assertTrue(analysis["ok"], msg=str(analysis["errors"]))
            severities = [f["severity"] for f in analysis["security_findings"]]
            self.assertEqual(severities, ["high", "medium", "info"])
            sarif_item = analysis["security_findings"][0]
            self.assertEqual(sarif_item["cwe"], "CWE-UNMAPPED")
            self.assertNotIn(fake_tok, sarif_item["title"])
            self.assertNotIn(fake_tok, sarif_item["evidence"])
            html_out = qmod.render_matrix_html(analysis)
            self.assertNotIn(fake_tok, html_out)

            # 2. Secret pasted into title (not evidence) must also trigger validate failure
            sec_doc = json.loads((qdir / "security-findings.json").read_text(encoding="utf-8"))
            sec_doc["findings"][0]["title"] = f"Leaked {fake_tok} in title"
            (qdir / "security-findings.json").write_text(json.dumps(sec_doc), encoding="utf-8")
            vres = run_cli(QUALITY_PY, "validate", str(qdir))
            self.assertEqual(vres.returncode, 1)
            self.assertIn("unredacted secret pattern in 'title'", vres.stdout)

    def test_flaky_aggregates_intra_run_duplicates_per_xml_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            hdir = Path(tmp)
            # Parameterized test with 1 passing row and 1 deterministically failing row in every run
            for idx in (1, 2, 3):
                (hdir / f"run-0{idx}.xml").write_text(
                    """<?xml version="1.0"?>
<testsuite name="param-suite">
  <testcase classname="auth" name="[REQ-001][TC-001] param_login" time="0.01" />
  <testcase classname="auth" name="[REQ-001][TC-001] param_login" time="0.02">
    <failure message="Deterministic bug on row 2" />
  </testcase>
</testsuite>""",
                    encoding="utf-8",
                )
            report = qmod.analyze_flaky_history(hdir)
            self.assertTrue(report["ok"])
            self.assertEqual(report["runs_analyzed"], 3)
            self.assertEqual(report["summary"]["flaky_count"], 0)
            self.assertEqual(report["summary"]["stable_fail_count"], 1)
            item = report["tests"][0]
            self.assertEqual(item["verdict"], "stable-fail")
            self.assertEqual(item["runs"], 3)
            self.assertEqual(item["flips"], 0)
            self.assertEqual(item["flip_rate_pct"], 0.0)


class _JUnitResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.records: list[tuple[unittest.TestCase, str, str]] = []

    def addSuccess(self, test: unittest.TestCase) -> None:
        super().addSuccess(test)
        self.records.append((test, "pass", ""))

    def addFailure(self, test: unittest.TestCase, err) -> None:
        super().addFailure(test, err)
        self.records.append((test, "fail", self._exc_info_to_string(err, test)))

    def addError(self, test: unittest.TestCase, err) -> None:
        super().addError(test, err)
        self.records.append((test, "error", self._exc_info_to_string(err, test)))

    def addSkip(self, test: unittest.TestCase, reason: str) -> None:
        super().addSkip(test, reason)
        self.records.append((test, "skipped", reason))


def _write_junit_xml(result: _JUnitResult, out_path: Path) -> None:
    # Emit only tests carrying @trace for clean 1:1 dogfooding traceability.
    traced = []
    for test, status, msg in result.records:
        method = getattr(test, test._testMethodName, None)
        tr = getattr(method, "_trace", None)
        if tr is not None:
            traced.append((test, tr[0], tr[1], status, msg))
    suite = ET.Element(
        "testsuite",
        attrib={
            "name": "quality-app-skill-dogfood",
            "tests": str(len(traced)),
            "failures": str(sum(1 for _, _, _, s, _ in traced if s == "fail")),
            "errors": str(sum(1 for _, _, _, s, _ in traced if s == "error")),
            "skipped": str(sum(1 for _, _, _, s, _ in traced if s == "skipped")),
        },
    )
    for test, req_id, tc_id, status, msg in traced:
        tc_el = ET.SubElement(
            suite,
            "testcase",
            attrib={
                "classname": test.__class__.__name__,
                "name": f"[{req_id}][{tc_id}] {test._testMethodName}",
                "time": "0.00",
            },
        )
        if status == "fail":
            ET.SubElement(tc_el, "failure", attrib={"message": "assertion failed"}).text = msg
        elif status == "error":
            ET.SubElement(tc_el, "error", attrib={"message": "runtime error"}).text = msg
        elif status == "skipped":
            ET.SubElement(tc_el, "skipped", attrib={"message": msg})
    out_path.parent.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(suite).write(out_path, encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--junit-out", type=Path, default=None, help="Emit JUnit XML for @trace-tagged tests.")
    args, remaining = parser.parse_known_args()
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromModule(sys.modules[__name__])
    runner = unittest.TextTestRunner(verbosity=2, resultclass=_JUnitResult)
    res = runner.run(suite)
    if args.junit_out is not None:
        _write_junit_xml(res, args.junit_out)
    raise SystemExit(0 if res.wasSuccessful() else 1)
