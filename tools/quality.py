#!/usr/bin/env python3
"""Zero-dependency CLI for Quality-app-skill.

Subcommands (M1):
  validate  Validate schemas, IDs, cross-file integrity, orphans, and stale tests.
  matrix    (Added in M4) Generate standalone HTML traceability matrix.
  gates     (Added in M4) Enforce quality-gates.json thresholds.

Exit codes:
  0  Success / all checks passed
  1  Validation, schema, or data integrity failure
  2  Quality gate threshold failure
  3  CLI usage or I/O error
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

EXIT_OK = 0
EXIT_VALIDATION_ERROR = 1
EXIT_GATE_FAILURE = 2
EXIT_IO_ERROR = 3

REQ_TAG_RE = re.compile(r"\[(REQ-\d{3,})\]")
TC_TAG_RE = re.compile(r"\[(TC-\d{3,})\]")
VALID_RESULT_STATUSES = {"pass", "fail", "blocked", "not-run"}


def resolve_schemas_dir() -> Path:
    """Resolve schemas/ in bundled skill layout first, then repository layout."""
    here = Path(__file__).resolve().parent
    bundled = here.parent / "schemas"
    if bundled.is_dir():
        return bundled
    return here.parent / "schemas"


def _check_type(value: Any, expected: str) -> bool:
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    if expected == "string":
        return isinstance(value, str)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "null":
        return value is None
    return False


def _resolve_ref(ref: str, root_schema: dict[str, Any]) -> dict[str, Any]:
    if not ref.startswith("#/"):
        raise ValueError(f"Unsupported $ref: {ref}")
    node: Any = root_schema
    for part in ref[2:].split("/"):
        node = node[part]
    return node


def validate_json_schema(
    instance: Any,
    schema: dict[str, Any],
    root_schema: dict[str, Any] | None = None,
    path: str = "$",
) -> list[str]:
    """Validate an instance against the subset of Draft 2020-12 used in schemas/."""
    root = root_schema if root_schema is not None else schema
    errors: list[str] = []

    if "$ref" in schema:
        target = _resolve_ref(schema["$ref"], root)
        errors.extend(validate_json_schema(instance, target, root, path))

    expected_type = schema.get("type")
    if expected_type is not None:
        if not _check_type(instance, expected_type):
            errors.append(f"{path}: expected type '{expected_type}', got '{type(instance).__name__}'")
            return errors

    if "enum" in schema and instance not in schema["enum"]:
        errors.append(f"{path}: value {instance!r} not in allowed enum {schema['enum']}")

    if isinstance(instance, str):
        if "minLength" in schema and len(instance) < schema["minLength"]:
            errors.append(f"{path}: string length {len(instance)} < minLength {schema['minLength']}")
        if "pattern" in schema and re.search(schema["pattern"], instance) is None:
            errors.append(f"{path}: value {instance!r} does not match pattern {schema['pattern']!r}")

    if isinstance(instance, (int, float)) and not isinstance(instance, bool):
        if "minimum" in schema and instance < schema["minimum"]:
            errors.append(f"{path}: value {instance} < minimum {schema['minimum']}")
        if "maximum" in schema and instance > schema["maximum"]:
            errors.append(f"{path}: value {instance} > maximum {schema['maximum']}")

    if isinstance(instance, list):
        if "minItems" in schema and len(instance) < schema["minItems"]:
            errors.append(f"{path}: array length {len(instance)} < minItems {schema['minItems']}")
        if schema.get("uniqueItems"):
            seen: list[str] = []
            for item in instance:
                key = json.dumps(item, sort_keys=True)
                if key in seen:
                    errors.append(f"{path}: duplicate item {item!r} violates uniqueItems")
                else:
                    seen.append(key)
        item_schema = schema.get("items")
        if item_schema is not None:
            for idx, item in enumerate(instance):
                errors.extend(validate_json_schema(item, item_schema, root, f"{path}[{idx}]"))

    if isinstance(instance, dict):
        for req_key in schema.get("required", []):
            if req_key not in instance:
                errors.append(f"{path}: missing required property '{req_key}'")
        props = schema.get("properties", {})
        addl = schema.get("additionalProperties", True)
        for key, val in instance.items():
            if key in props:
                errors.extend(validate_json_schema(val, props[key], root, f"{path}.{key}"))
            elif addl is False:
                errors.append(f"{path}: unexpected property '{key}'")
            elif isinstance(addl, dict):
                errors.extend(validate_json_schema(val, addl, root, f"{path}.{key}"))

    return errors


def load_json_file(path: Path) -> tuple[Any | None, str | None]:
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        return None, f"{path}: unable to read file ({exc})"
    try:
        return json.loads(raw), None
    except json.JSONDecodeError as exc:
        return None, f"{path}: malformed JSON at line {exc.lineno} col {exc.colno}: {exc.msg}"


def _extract_tags(text: str) -> tuple[set[str], set[str]]:
    return set(REQ_TAG_RE.findall(text)), set(TC_TAG_RE.findall(text))


def _status_from_testcase(tc_elem: ET.Element) -> tuple[str, str]:
    failure = tc_elem.find("failure")
    if failure is not None:
        msg = failure.attrib.get("message") or (failure.text or "").strip()
        return "fail", msg
    error = tc_elem.find("error")
    if error is not None:
        msg = error.attrib.get("message") or (error.text or "").strip()
        return "fail", msg
    skipped = tc_elem.find("skipped")
    if skipped is not None:
        stype = skipped.attrib.get("type", "")
        smsg = skipped.attrib.get("message", "")
        body = (skipped.text or "").strip()
        combined = f"{stype} {smsg} {body}".strip()
        if "blocked" in combined.lower():
            return "blocked", smsg or body or stype
        return "not-run", smsg or body or stype
    return "pass", ""


def _iter_junit_testcases(elem: ET.Element, inherited_reqs: set[str]):
    if elem.tag == "testsuite":
        suite_reqs, _ = _extract_tags(elem.attrib.get("name", ""))
        next_reqs = inherited_reqs | suite_reqs
        for child in elem:
            yield from _iter_junit_testcases(child, next_reqs)
    elif elem.tag == "testcase":
        yield elem, inherited_reqs
    else:
        for child in elem:
            yield from _iter_junit_testcases(child, inherited_reqs)


def ingest_results(results_dir: Path) -> tuple[list[dict[str, Any]], list[str]]:
    """Ingest *.xml (JUnit) and *.json result files from results_dir in sorted order."""
    records: list[dict[str, Any]] = []
    errors: list[str] = []
    if not results_dir.exists():
        return records, errors
    if not results_dir.is_dir():
        return records, [f"{results_dir}: results path is not a directory"]

    files = sorted(
        (p for p in results_dir.rglob("*") if p.is_file() and p.suffix.lower() in {".xml", ".json"}),
        key=lambda p: p.relative_to(results_dir).as_posix(),
    )
    for fpath in files:
        rel = fpath.relative_to(results_dir).as_posix()
        if fpath.suffix.lower() == ".xml":
            try:
                tree = ET.parse(fpath)
            except (ET.ParseError, OSError) as exc:
                errors.append(f"results/{rel}: malformed JUnit XML ({exc})")
                continue
            root = tree.getroot()
            for tc_elem, suite_reqs in _iter_junit_testcases(root, set()):
                name = tc_elem.attrib.get("name", "")
                classname = tc_elem.attrib.get("classname", "")
                reqs, tcs = _extract_tags(f"{name} {classname}")
                reqs |= suite_reqs
                props = tc_elem.find("properties")
                if props is not None:
                    for prop in props.findall("property"):
                        pname = prop.attrib.get("name", "").lower()
                        pval = prop.attrib.get("value", "")
                        preqs, ptcs = _extract_tags(pval)
                        reqs |= preqs
                        tcs |= ptcs
                        if pname in {"req_id", "req", "requirement"} and re.fullmatch(r"REQ-\d{3,}", pval.strip()):
                            reqs.add(pval.strip())
                        if pname in {"req_ids", "requirements"}:
                            for token in re.split(r"[\s,;]+", pval.strip()):
                                if re.fullmatch(r"REQ-\d{3,}", token):
                                    reqs.add(token)
                        if pname in {"tc_id", "tc", "test_case"} and re.fullmatch(r"TC-\d{3,}", pval.strip()):
                            tcs.add(pval.strip())
                        if pname in {"tc_ids", "test_cases"}:
                            for token in re.split(r"[\s,;]+", pval.strip()):
                                if re.fullmatch(r"TC-\d{3,}", token):
                                    tcs.add(token)
                status, message = _status_from_testcase(tc_elem)
                duration_ms = 0
                raw_time = tc_elem.attrib.get("time")
                if raw_time:
                    try:
                        duration_ms = max(0, round(float(raw_time) * 1000))
                    except ValueError:
                        errors.append(f"results/{rel}: invalid time attribute {raw_time!r} on testcase {name!r}")
                records.append(
                    {
                        "source": rel,
                        "raw_name": name or classname or "<unnamed>",
                        "tc_ids": sorted(tcs),
                        "req_ids": sorted(reqs),
                        "status": status,
                        "duration_ms": duration_ms,
                        "message": message,
                    }
                )
        else:
            data, err = load_json_file(fpath)
            if err:
                errors.append(err)
                continue
            if not isinstance(data, dict) or data.get("schema_version") != "1.0" or not isinstance(data.get("results"), list):
                errors.append(f"results/{rel}: JSON results must have schema_version '1.0' and array 'results'")
                continue
            for idx, entry in enumerate(data["results"]):
                if not isinstance(entry, dict):
                    errors.append(f"results/{rel}: results[{idx}] must be an object")
                    continue
                tc_id = entry.get("tc_id")
                status = entry.get("status")
                if not isinstance(tc_id, str) or not re.fullmatch(r"TC-\d{3,}", tc_id):
                    errors.append(f"results/{rel}: results[{idx}].tc_id must match TC-###")
                    continue
                if status not in VALID_RESULT_STATUSES:
                    errors.append(
                        f"results/{rel}: results[{idx}].status {status!r} not in {sorted(VALID_RESULT_STATUSES)}"
                    )
                    continue
                raw_reqs = entry.get("req_ids", [])
                if not isinstance(raw_reqs, list) or not all(isinstance(r, str) for r in raw_reqs):
                    errors.append(f"results/{rel}: results[{idx}].req_ids must be an array of strings")
                    continue
                duration_ms = entry.get("duration_ms", 0)
                if not isinstance(duration_ms, (int, float)) or isinstance(duration_ms, bool) or duration_ms < 0:
                    errors.append(f"results/{rel}: results[{idx}].duration_ms must be a non-negative number")
                    continue
                records.append(
                    {
                        "source": rel,
                        "raw_name": entry.get("runner", "json-result"),
                        "tc_ids": [tc_id],
                        "req_ids": sorted(set(raw_reqs)),
                        "status": status,
                        "duration_ms": round(duration_ms),
                        "message": str(entry.get("message", "")),
                    }
                )
    return records, errors


def validate_quality_dir(
    quality_dir: Path,
    results_dir: Path | None = None,
    allow_orphans: bool = False,
) -> dict[str, Any]:
    """Validate schemas, ID uniqueness, referential integrity, orphans, and staleness."""
    errors: list[str] = []
    warnings: list[str] = []
    orphan_reqs: list[str] = []
    orphan_tests: list[str] = []
    stale_tcs: list[str] = []

    if not quality_dir.is_dir():
        return {
            "ok": False,
            "io_error": True,
            "errors": [f"{quality_dir}: directory does not exist"],
            "warnings": [],
            "orphan_requirements": [],
            "orphan_tests": [],
            "stale_test_cases": [],
        }

    schemas_dir = resolve_schemas_dir()
    req_schema, err = load_json_file(schemas_dir / "requirements.schema.json")
    if err:
        return {"ok": False, "io_error": True, "errors": [err], "warnings": [], "orphan_requirements": [], "orphan_tests": [], "stale_test_cases": []}
    tc_schema, err = load_json_file(schemas_dir / "test-cases.schema.json")
    if err:
        return {"ok": False, "io_error": True, "errors": [err], "warnings": [], "orphan_requirements": [], "orphan_tests": [], "stale_test_cases": []}
    gates_schema, err = load_json_file(schemas_dir / "quality-gates.schema.json")
    if err:
        return {"ok": False, "io_error": True, "errors": [err], "warnings": [], "orphan_requirements": [], "orphan_tests": [], "stale_test_cases": []}

    req_path = quality_dir / "requirements.json"
    tc_path = quality_dir / "test-cases.json"
    gates_path = quality_dir / "quality-gates.json"

    req_data, err = load_json_file(req_path)
    if err:
        errors.append(err)
    else:
        errors.extend(f"requirements.json: {e}" for e in validate_json_schema(req_data, req_schema))

    tc_data, err = load_json_file(tc_path)
    if err:
        errors.append(err)
    else:
        errors.extend(f"test-cases.json: {e}" for e in validate_json_schema(tc_data, tc_schema))

    if gates_path.exists():
        gates_data, err = load_json_file(gates_path)
        if err:
            errors.append(err)
        else:
            errors.extend(f"quality-gates.json: {e}" for e in validate_json_schema(gates_data, gates_schema))

    # Stop semantic checks only if top-level arrays cannot be read
    reqs_list = req_data.get("requirements", []) if isinstance(req_data, dict) else []
    tcs_list = tc_data.get("test_cases", []) if isinstance(tc_data, dict) else []

    req_by_id: dict[str, dict[str, Any]] = {}
    for req in reqs_list if isinstance(reqs_list, list) else []:
        if not isinstance(req, dict):
            continue
        rid = req.get("id")
        if not isinstance(rid, str):
            continue
        if rid in req_by_id:
            errors.append(f"requirements.json: duplicate requirement ID '{rid}'")
            continue
        req_by_id[rid] = req
        if req.get("type") == "nfr" and not req.get("nfr_category"):
            errors.append(f"requirements.json: {rid} has type 'nfr' but is missing 'nfr_category'")

    for rid, req in sorted(req_by_id.items()):
        for dep in req.get("depends_on", []) or []:
            if dep == rid:
                errors.append(f"requirements.json: {rid} cannot list itself in depends_on")
            elif dep not in req_by_id:
                errors.append(f"requirements.json: {rid}.depends_on references unknown requirement '{dep}'")
        sup = req.get("superseded_by")
        if sup is not None:
            if sup == rid:
                errors.append(f"requirements.json: {rid} cannot supersede itself")
            elif sup not in req_by_id:
                errors.append(f"requirements.json: {rid}.superseded_by references unknown requirement '{sup}'")

    tc_by_id: dict[str, dict[str, Any]] = {}
    req_to_active_tcs: dict[str, list[str]] = {rid: [] for rid in req_by_id}
    for tc in tcs_list if isinstance(tcs_list, list) else []:
        if not isinstance(tc, dict):
            continue
        tid = tc.get("id")
        if not isinstance(tid, str):
            continue
        if tid in tc_by_id:
            errors.append(f"test-cases.json: duplicate test case ID '{tid}'")
            continue
        tc_by_id[tid] = tc
        if tc.get("automation_status") == "quarantined" and not tc.get("quarantine_reason"):
            errors.append(f"test-cases.json: {tid} is quarantined but missing 'quarantine_reason'")

        is_active_tc = tc.get("automation_status") != "deprecated"
        tc_req_ids = tc.get("req_ids", []) if isinstance(tc.get("req_ids"), list) else []
        req_versions = tc.get("req_versions", {}) if isinstance(tc.get("req_versions"), dict) else {}
        is_stale = False

        for rid in tc_req_ids:
            if not isinstance(rid, str):
                continue
            if rid not in req_by_id:
                msg = f"test-cases.json: {tid} references unknown requirement '{rid}'"
                errors.append(msg)
                orphan_tests.append(f"{tid} -> {rid} (unknown REQ)")
                continue
            if is_active_tc and req_by_id[rid].get("status") == "deprecated":
                msg = f"test-cases.json: active test {tid} references deprecated requirement '{rid}'"
                orphan_tests.append(f"{tid} -> {rid} (deprecated REQ)")
                if allow_orphans:
                    warnings.append(f"ORPHAN TEST: {msg}")
                else:
                    errors.append(msg)
            if is_active_tc:
                req_to_active_tcs[rid].append(tid)
                recorded_ver = req_versions.get(rid)
                current_ver = req_by_id[rid].get("version")
                if isinstance(recorded_ver, int) and isinstance(current_ver, int) and recorded_ver < current_ver:
                    is_stale = True
                    warnings.append(
                        f"STALE TEST: {tid} was designed for {rid} v{recorded_ver}, current version is v{current_ver}"
                    )
        if is_stale:
            stale_tcs.append(tid)

    for rid, req in sorted(req_by_id.items()):
        if req.get("status") == "deprecated":
            continue
        if not req_to_active_tcs.get(rid):
            orphan_reqs.append(rid)
            msg = f"ORPHAN REQUIREMENT: {rid} ('{req.get('title', '')}') has no active mapped test cases"
            if allow_orphans:
                warnings.append(msg)
            else:
                errors.append(msg)

    res_dir = results_dir if results_dir is not None else quality_dir / "results"
    records, res_errors = ingest_results(res_dir)
    errors.extend(res_errors)
    for rec in records:
        if not rec["tc_ids"]:
            label = f"{rec['source']}::{rec['raw_name']} (untagged)"
            orphan_tests.append(label)
            msg = f"ORPHAN TEST RESULT: {label} has no [TC-###] tag"
            if allow_orphans:
                warnings.append(msg)
            else:
                errors.append(msg)
            continue
        for tid in rec["tc_ids"]:
            if tid not in tc_by_id:
                label = f"{rec['source']}::{rec['raw_name']} ({tid} unknown)"
                orphan_tests.append(label)
                msg = f"ORPHAN TEST RESULT: {label} does not exist in test-cases.json"
                if allow_orphans:
                    warnings.append(msg)
                else:
                    errors.append(msg)
                continue
            expected_reqs = set(tc_by_id[tid].get("req_ids", []))
            for rid in rec["req_ids"]:
                if rid not in expected_reqs:
                    label = f"{rec['source']}::{rec['raw_name']} ({tid} tagged {rid}, expected {sorted(expected_reqs)})"
                    orphan_tests.append(label)
                    msg = f"ORPHAN TEST RESULT: {label}"
                    if allow_orphans:
                        warnings.append(msg)
                    else:
                        errors.append(msg)

    return {
        "ok": len(errors) == 0,
        "io_error": False,
        "requirements_count": len(req_by_id),
        "test_cases_count": len(tc_by_id),
        "results_count": len(records),
        "orphan_requirements": sorted(set(orphan_reqs)),
        "orphan_tests": sorted(set(orphan_tests)),
        "stale_test_cases": sorted(set(stale_tcs)),
        "warnings": warnings,
        "errors": errors,
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="quality.py",
        description="Zero-dependency QA traceability, validation, and quality-gate CLI.",
        epilog="Exit codes: 0=pass, 1=validation error, 2=gate failure, 3=CLI/IO error.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_val = sub.add_parser(
        "validate",
        help="Validate schemas, IDs, cross-file integrity, orphans, and stale tests.",
    )
    p_val.add_argument("quality_dir", type=Path, help="Path to quality/ directory.")
    p_val.add_argument("--results", type=Path, default=None, help="Override results directory.")
    p_val.add_argument(
        "--allow-orphans",
        action="store_true",
        help="Downgrade orphan requirements and orphan test results from errors to warnings.",
    )
    p_val.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="Output format (default: text).",
    )

    p_mat = sub.add_parser(
        "matrix",
        help="Generate standalone zero-CDN HTML traceability matrix.",
    )
    p_mat.add_argument("quality_dir", type=Path, help="Path to quality/ directory.")
    p_mat.add_argument("--results", type=Path, default=None, help="Override results directory.")
    p_mat.add_argument("--out", type=Path, default=None, help="Output HTML path.")
    p_mat.add_argument("--generated-at", default=None, help="Optional ISO-8601 timestamp string.")

    p_gate = sub.add_parser(
        "gates",
        help="Enforce quality-gates.json thresholds against current results.",
    )
    p_gate.add_argument("quality_dir", type=Path, help="Path to quality/ directory.")
    p_gate.add_argument("--results", type=Path, default=None, help="Override results directory.")
    p_gate.add_argument("--gates", type=Path, default=None, help="Override quality-gates.json path.")
    p_gate.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="Output format (default: text).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return EXIT_OK if exc.code == 0 else EXIT_IO_ERROR

    if args.command == "validate":
        report = validate_quality_dir(args.quality_dir, results_dir=args.results, allow_orphans=args.allow_orphans)
        if args.format == "json":
            print(json.dumps(report, indent=2, sort_keys=True))
        else:
            status = "PASS" if report["ok"] else "FAIL"
            print(f"[{status}] validate {args.quality_dir}")
            print(
                f"  requirements={report.get('requirements_count', 0)} "
                f"test_cases={report.get('test_cases_count', 0)} "
                f"results={report.get('results_count', 0)} "
                f"orphan_reqs={len(report['orphan_requirements'])} "
                f"orphan_tests={len(report['orphan_tests'])} "
                f"stale_tcs={len(report['stale_test_cases'])}"
            )
            for w in report["warnings"]:
                print(f"  WARN: {w}")
            for e in report["errors"]:
                print(f"  ERROR: {e}")
        if report.get("io_error"):
            return EXIT_IO_ERROR
        return EXIT_OK if report["ok"] else EXIT_VALIDATION_ERROR

    print(f"ERROR: '{args.command}' is implemented in Milestone M4.", file=sys.stderr)
    return EXIT_IO_ERROR


if __name__ == "__main__":
    raise SystemExit(main())
