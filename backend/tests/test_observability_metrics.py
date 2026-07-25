"""Tests for observability metrics builder."""

import pytest
from datetime import datetime, timezone, timedelta
from unittest.mock import MagicMock
from app.observability.metrics import build_project_metrics


def _req(**kwargs):
    defaults = {
        "id": "r1", "action_type": "generate_planning_draft",
        "specialist_agent": "planning_agent", "target_stage": "planning",
        "status": "executed", "failure_reason": None,
        "executing_at": datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc),
        "executed_at": datetime(2026, 1, 1, 0, 0, 1, tzinfo=timezone.utc),
        "failed_at": None, "created_at": datetime(2026, 1, 1, tzinfo=timezone.utc),
        "approved_at": datetime(2026, 1, 1, 0, 0, 0, 500000, tzinfo=timezone.utc),
    }
    defaults.update(kwargs)
    m = MagicMock()
    for k, v in defaults.items():
        setattr(m, k, v)
    return m


def test_total_count():
    reqs = [_req(id="r1"), _req(id="r2")]
    m = build_project_metrics(reqs, [])
    assert m["total_requests"] == 2


def test_success_failure_counts():
    reqs = [
        _req(id="r1", status="executed"),
        _req(id="r2", status="failed", failure_reason="err", failed_at=datetime(2026, 1, 1, 0, 0, 1, tzinfo=timezone.utc)),
        _req(id="r3", status="cancelled", executing_at=None, executed_at=None),
    ]
    m = build_project_metrics(reqs, [])
    assert m["success_count"] == 1
    assert m["failure_count"] == 1
    assert m["cancelled_count"] == 1


def test_average_duration():
    reqs = [
        _req(id="r1", executing_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
             executed_at=datetime(2026, 1, 1, 0, 0, 2, tzinfo=timezone.utc)),
        _req(id="r2", executing_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
             executed_at=datetime(2026, 1, 1, 0, 0, 4, tzinfo=timezone.utc)),
    ]
    m = build_project_metrics(reqs, [])
    assert m["average_execution_duration_ms"] == 3000


def test_agent_breakdown():
    reqs = [_req(id="r1"), _req(id="r2", specialist_agent="design_handoff_agent",
                                 action_type="generate_design_artifact", target_stage="design")]
    m = build_project_metrics(reqs, [])
    assert len(m["agent_breakdown"]) == 2


def test_action_breakdown():
    reqs = [_req(id="r1"), _req(id="r2")]
    m = build_project_metrics(reqs, [])
    assert len(m["action_breakdown"]) == 1
    assert m["action_breakdown"][0]["request_count"] == 2


def test_failure_categories():
    reqs = [
        _req(id="r1", status="failed", failure_reason="Specialist service error",
             failed_at=datetime(2026, 1, 1, 0, 0, 1, tzinfo=timezone.utc)),
    ]
    m = build_project_metrics(reqs, [])
    assert "specialist_service_error" in m["most_common_failure_categories"]


def test_metrics_no_secrets():
    reqs = [_req(id="r1")]
    m = build_project_metrics(reqs, [])
    m_str = str(m)
    assert "api_key" not in m_str.lower()
    assert "secret" not in m_str.lower()
