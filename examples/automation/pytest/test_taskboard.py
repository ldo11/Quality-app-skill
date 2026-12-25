"""Reference Pytest suite demonstrating Quality-app-skill traceability tagging.

Run with:
    pytest examples/automation/pytest --junitxml=pytest-junit.xml
"""

from __future__ import annotations

import re

import pytest

TITLE_MAX = 120
VALID_TRANSITIONS = {
    "todo": {"in_progress"},
    "in_progress": {"done"},
    "done": {"archived"},
    "archived": set(),
}


def validate_task_title(title: str | None) -> tuple[bool, str]:
    if title is None or not title.strip():
        return False, "title is required"
    if len(title) > TITLE_MAX:
        return False, f"title exceeds {TITLE_MAX} characters"
    return True, ""


def transition_task(current: str, target: str) -> bool:
    return target in VALID_TRANSITIONS.get(current, set())


def extract_trace_tags(text: str) -> tuple[list[str], list[str]]:
    return re.findall(r"\[(REQ-\d{3,})\]", text), re.findall(r"\[(TC-\d{3,})\]", text)


@pytest.mark.trace("REQ-001", "TC-001")
def test_valid_task_title_passes() -> None:
    ok, err = validate_task_title("Prepare v1.0 release notes")
    assert ok is True
    assert err == ""


@pytest.mark.trace("REQ-001", "TC-003")
@pytest.mark.parametrize(
    ("title", "expected_ok"),
    [
        ("", False),
        ("   ", False),
        ("a", True),
        ("a" * 120, True),
        ("a" * 121, False),
    ],
)
def test_task_title_boundaries(title: str, expected_ok: bool) -> None:
    ok, _ = validate_task_title(title)
    assert ok is expected_ok


@pytest.mark.trace("REQ-004", "TC-009")
def test_state_transition_forbids_todo_to_archived() -> None:
    assert transition_task("todo", "in_progress") is True
    assert transition_task("todo", "archived") is False


@pytest.mark.trace("REQ-006", "TC-014")
@pytest.mark.skip(reason="BLOCKED: awaiting sandbox webhook endpoint credential")
def test_webhook_delivery_retry() -> None:
    raise AssertionError("Should be skipped while blocked")
