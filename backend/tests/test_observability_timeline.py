"""Tests for observability timeline builder."""

import pytest
from datetime import datetime, timezone, timedelta
from unittest.mock import MagicMock

from app.observability.timeline import (
    build_request_timeline_entry,
    build_request_detail,
    build_event_group,
)


def _mock_request(**kwargs):
    defaults = {
        "id": "req-1", "title": "Test Request", "action_type": "generate_planning_draft",
        "specialist_agent": "planning_agent", "target_stage": "planning",
        "status": "executed", "created_at": datetime(2026, 1, 1, tzinfo=timezone.utc),
        "updated_at": datetime(2026, 1, 1, 0, 1, tzinfo=timezone.utc),
        "executing_at": datetime(2026, 1, 1, 0, 0, 30, tzinfo=timezone.utc),
        "executed_at": datetime(2026, 1, 1, 0, 1, tzinfo=timezone.utc),
        "failed_at": None, "cancelled_at": None, "stale_at": None,
        "approved_at": datetime(2026, 1, 1, 0, 0, 15, tzinfo=timezone.utc),
        "rejected_at": None,
        "result_artifact_type": "planning_draft", "result_artifact_id": "art-1",
        "failure_reason": None, "stale_reason": None,
    }
    defaults.update(kwargs)
    m = MagicMock()
    for k, v in defaults.items():
        setattr(m, k, v)
    return m


def _mock_event(**kwargs):
    defaults = {
        "id": "ev-1", "event_type": "proposed", "event_category": "lifecycle",
        "event_status": "proposed", "message": "Request proposed",
        "created_at": datetime(2026, 1, 1, tzinfo=timezone.utc),
        "duration_ms": None, "attempt_number": 1, "safe_details_json": None,
    }
    defaults.update(kwargs)
    m = MagicMock()
    for k, v in defaults.items():
        setattr(m, k, v)
    return m


def test_timeline_entry_has_correct_fields():
    req = _mock_request()
    entry = build_request_timeline_entry(req)
    assert entry["request_id"] == "req-1"
    assert entry["status"] == "executed"
    assert entry["duration_ms"] is not None
    assert entry["current_state_label"] == "Execution completed successfully"


def test_timeline_duration_computed():
    req = _mock_request()
    entry = build_request_timeline_entry(req)
    assert entry["duration_ms"] == 30000  # 30 seconds


def test_timeline_failed_has_category():
    req = _mock_request(status="failed", failure_reason="Specialist service error",
                         failed_at=datetime(2026, 1, 1, 0, 1, tzinfo=timezone.utc))
    entry = build_request_timeline_entry(req)
    assert entry["current_failure_category"] is not None


def test_timeline_stale_surfaced():
    req = _mock_request(status="stale", stale_reason="State changed",
                         executing_at=None, executed_at=None)
    entry = build_request_timeline_entry(req)
    assert entry["current_state_label"] == "Request became stale"
    assert "stale" in entry["safe_message"].lower()


def test_request_detail_has_timestamps():
    req = _mock_request()
    detail = build_request_detail(req)
    assert detail["approved_at"] is not None
    assert detail["executed_at"] is not None
    assert detail["result_artifact_id"] == "art-1"


def test_events_ordered_chronologically():
    ev1 = _mock_event(id="ev-1", created_at=datetime(2026, 1, 1, 0, 2, tzinfo=timezone.utc))
    ev2 = _mock_event(id="ev-2", created_at=datetime(2026, 1, 1, 0, 1, tzinfo=timezone.utc))
    group = build_event_group("req-1", [ev1, ev2])
    assert group["events"][0]["event_id"] == "ev-2"  # earlier first
    assert group["events"][1]["event_id"] == "ev-1"


def test_result_linked_appears():
    req = _mock_request()
    detail = build_request_detail(req)
    assert detail["result_artifact_type"] == "planning_draft"
    assert detail["result_artifact_id"] == "art-1"


def test_terminal_state_computed():
    for status, label in [
        ("executed", "Execution completed successfully"),
        ("failed", "Execution failed"),
        ("cancelled", "Cancelled by user"),
    ]:
        req = _mock_request(status=status)
        entry = build_request_timeline_entry(req)
        assert entry["current_state_label"] == label
