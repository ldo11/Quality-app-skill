"""Pytest conftest hook emitting [REQ-###] and [TC-###] as JUnit XML properties."""

from __future__ import annotations

import pytest


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    for item in items:
        mark = item.get_closest_marker("trace")
        if mark is None or len(mark.args) < 2:
            continue
        *req_ids, tc_id = mark.args
        item.user_properties.append(("req_ids", ",".join(str(r) for r in req_ids)))
        item.user_properties.append(("tc_id", str(tc_id)))
