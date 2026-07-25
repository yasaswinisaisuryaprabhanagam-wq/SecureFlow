"""Tests for observability Pydantic schemas."""

import pytest
from app.observability.schemas import (
    ObservabilityResponse, EventDetail, EventGroup, TimelineEntry,
    RequestDetail, MetricsResponse, EventListItem, EventDetailResponse,
)


def test_valid_observability_output():
    resp = ObservabilityResponse(
        summary="1 request. 1 succeeded.",
        project_id="p1",
        generated_at="2026-01-01T00:00:00Z",
        request_count=1,
        event_count=2,
    )
    assert resp.project_id == "p1"
    assert resp.request_count == 1


def test_timeline_entry_valid():
    entry = TimelineEntry(
        request_id="r1", title="Test", action_type="generate_planning_draft",
        specialist_agent="planning_agent", target_stage="planning",
        status="executed", current_state_label="Done", safe_message="OK",
    )
    assert entry.status == "executed"


def test_event_detail_valid():
    ev = EventDetail(
        event_id="ev1", event_type="proposed", event_category="lifecycle",
        event_status="proposed", message="Created",
    )
    assert ev.event_type == "proposed"


def test_metrics_response_defaults():
    m = MetricsResponse()
    assert m.total_requests == 0
    assert m.success_count == 0


def test_request_detail_valid():
    rd = RequestDetail(
        request_id="r1", title="T", action_type="generate_planning_draft",
        specialist_agent="planning_agent", target_stage="planning",
        status="executed",
    )
    assert rd.failure_category is None


def test_event_list_item_valid():
    item = EventListItem(
        event_id="e1", agent_execution_request_id="r1",
        event_type="proposed", event_category="lifecycle",
        event_status="proposed", action_type="generate_planning_draft",
        specialist_agent="planning_agent", target_stage="planning",
        message="Created",
    )
    assert item.event_type == "proposed"


def test_event_detail_response_valid():
    resp = EventDetailResponse(
        event_id="e1", project_id="p1", agent_execution_request_id="r1",
        event_type="executed", event_category="execution",
        event_status="executed", action_type="generate_planning_draft",
        specialist_agent="planning_agent", target_stage="planning",
        message="Done",
    )
    assert resp.is_retriable is False
