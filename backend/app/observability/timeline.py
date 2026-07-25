"""Timeline builder for agent execution observability."""

from datetime import datetime
from typing import Optional

from app.models import AgentExecutionRequest, ExecutionEvent
from app.observability.categories import classify_failure


def _ms_between(start: datetime | None, end: datetime | None) -> int | None:
    if start and end:
        delta = (end - start).total_seconds() * 1000
        return max(0, int(delta))
    return None


def _state_label(status: str) -> str:
    labels = {
        "proposed": "Request proposed",
        "inputs_required": "Waiting for inputs",
        "ready_for_approval": "Ready for human approval",
        "approved": "Approved, awaiting execution",
        "rejected": "Rejected by user",
        "executing": "Execution in progress",
        "executed": "Execution completed successfully",
        "failed": "Execution failed",
        "cancelled": "Cancelled by user",
        "stale": "Request became stale",
    }
    return labels.get(status, status)


def build_request_timeline_entry(req: AgentExecutionRequest) -> dict:
    """Build a single timeline entry from an execution request."""
    duration = _ms_between(req.executing_at, req.executed_at or req.failed_at)
    failure_cat = classify_failure(req.failure_reason) if req.status == "failed" else None

    return {
        "request_id": req.id,
        "title": req.title,
        "action_type": req.action_type,
        "specialist_agent": req.specialist_agent,
        "target_stage": req.target_stage,
        "status": req.status,
        "created_at": req.created_at.isoformat() if req.created_at else None,
        "updated_at": req.updated_at.isoformat() if req.updated_at else None,
        "duration_ms": duration,
        "current_failure_category": failure_cat,
        "current_state_label": _state_label(req.status),
        "safe_message": _build_safe_message(req),
    }


def build_request_detail(req: AgentExecutionRequest) -> dict:
    """Build detailed request info for observability."""
    duration = _ms_between(req.executing_at, req.executed_at or req.failed_at)
    failure_cat = classify_failure(req.failure_reason) if req.status == "failed" else None

    return {
        "request_id": req.id,
        "title": req.title,
        "action_type": req.action_type,
        "specialist_agent": req.specialist_agent,
        "target_stage": req.target_stage,
        "status": req.status,
        "created_at": req.created_at.isoformat() if req.created_at else None,
        "updated_at": req.updated_at.isoformat() if req.updated_at else None,
        "approved_at": req.approved_at.isoformat() if req.approved_at else None,
        "executed_at": req.executed_at.isoformat() if req.executed_at else None,
        "failed_at": req.failed_at.isoformat() if req.failed_at else None,
        "cancelled_at": req.cancelled_at.isoformat() if req.cancelled_at else None,
        "stale_at": req.stale_at.isoformat() if req.stale_at else None,
        "duration_ms": duration,
        "result_artifact_type": req.result_artifact_type,
        "result_artifact_id": req.result_artifact_id,
        "failure_category": failure_cat,
        "safe_debug_summary": _build_safe_debug(req),
    }


def build_event_group(request_id: str, events: list[ExecutionEvent]) -> dict:
    """Build an event group for a request."""
    sorted_events = sorted(events, key=lambda e: e.created_at)
    return {
        "request_id": request_id,
        "events": [
            {
                "event_id": ev.id,
                "event_type": ev.event_type,
                "event_category": ev.event_category,
                "event_status": ev.event_status,
                "message": ev.message,
                "created_at": ev.created_at.isoformat() if ev.created_at else None,
                "duration_ms": ev.duration_ms,
                "attempt_number": ev.attempt_number,
                "safe_details": _safe_json(ev.safe_details_json),
            }
            for ev in sorted_events
        ],
    }


def _build_safe_message(req: AgentExecutionRequest) -> str:
    if req.status == "executed":
        return f"Successfully executed {req.action_type} via {req.specialist_agent}."
    if req.status == "failed":
        return f"Execution of {req.action_type} failed: {(req.failure_reason or 'unknown')[:200]}"
    if req.status == "stale":
        return f"Request became stale: {(req.stale_reason or 'state changed')[:200]}"
    if req.status == "cancelled":
        return f"Request for {req.action_type} was cancelled."
    if req.status == "rejected":
        return f"Request for {req.action_type} was rejected."
    return f"Request for {req.action_type} is {req.status}."


def _build_safe_debug(req: AgentExecutionRequest) -> str | None:
    if req.status == "failed" and req.failure_reason:
        cat = classify_failure(req.failure_reason)
        return f"Failure category: {cat}. Reason: {req.failure_reason[:300]}"
    if req.status == "stale" and req.stale_reason:
        return f"Stale reason: {req.stale_reason[:300]}"
    return None


def _safe_json(json_str: str | None) -> dict:
    if not json_str:
        return {}
    import json
    try:
        return json.loads(json_str)
    except (json.JSONDecodeError, TypeError):
        return {}
