"""Observability service layer.

Provides event recording and query functions for agent execution observability.
Does not mutate execution state. Read-only for existing requests.
"""

import json
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AgentExecutionRequest, AuditLog, ExecutionEvent, Project, User
from app.observability.categories import classify_failure
from app.observability.metrics import build_project_metrics
from app.observability.summaries import build_request_debug_notes, build_safe_execution_summary
from app.observability.timeline import (
    build_event_group,
    build_request_detail,
    build_request_timeline_entry,
)


async def _get_project_for_user(db: AsyncSession, project_id: str, user: User):
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


def record_execution_event(
    db: AsyncSession,
    project_id: str,
    owner_id: str,
    request_id: str,
    event_type: str,
    event_category: str,
    event_status: str,
    action_type: str,
    specialist_agent: str,
    target_stage: str,
    message: str,
    user_id: str,
    safe_details: dict | None = None,
    duration_ms: int | None = None,
    attempt_number: int = 1,
    is_retriable: bool = False,
) -> None:
    """Record an append-only execution event. Synchronous db.add — caller must commit."""
    safe = safe_details or {}
    # Strip any sensitive keys
    for key in ("diff_text", "api_key", "secret", "password", "token", "prompt", "completion"):
        safe.pop(key, None)

    db.add(ExecutionEvent(
        project_id=project_id,
        owner_id=owner_id,
        agent_execution_request_id=request_id,
        event_type=event_type,
        event_category=event_category,
        event_status=event_status,
        action_type=action_type,
        specialist_agent=specialist_agent,
        target_stage=target_stage,
        message=message[:500],
        safe_details_json=json.dumps(safe, default=str) if safe else None,
        created_by_user_id=user_id,
        duration_ms=duration_ms,
        attempt_number=attempt_number,
        is_retriable=is_retriable,
    ))


async def get_project_observability(
    db: AsyncSession, project_id: str, user: User,
) -> dict | None:
    """Get full observability data for a project."""
    project = await _get_project_for_user(db, project_id, user)
    if project is None:
        return None

    requests = await _get_requests(db, project_id)
    events = await _get_events(db, project_id)

    metrics = build_project_metrics(requests, events)
    timeline = [build_request_timeline_entry(r) for r in requests]
    request_details = [build_request_detail(r) for r in requests]

    # Build event groups per request
    events_by_req: dict[str, list[ExecutionEvent]] = {}
    for ev in events:
        events_by_req.setdefault(ev.agent_execution_request_id, []).append(ev)
    event_groups = [
        build_event_group(rid, evs) for rid, evs in events_by_req.items()
    ]

    summary = build_safe_execution_summary(metrics)
    debug_notes = build_request_debug_notes(requests, events)

    return {
        "summary": summary,
        "project_id": project_id,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "request_count": len(requests),
        "event_count": len(events),
        "metrics": metrics,
        "timeline": timeline,
        "requests": request_details,
        "event_groups": event_groups,
        "agent_breakdown": metrics.get("agent_breakdown", []),
        "action_breakdown": metrics.get("action_breakdown", []),
        "safe_debug_notes": debug_notes,
    }


async def get_request_timeline(
    db: AsyncSession, project_id: str, request_id: str, user: User,
) -> dict | None:
    """Get timeline for a specific execution request."""
    project = await _get_project_for_user(db, project_id, user)
    if project is None:
        return None

    result = await db.execute(
        select(AgentExecutionRequest).where(
            AgentExecutionRequest.id == request_id,
            AgentExecutionRequest.project_id == project_id,
        )
    )
    req = result.scalar_one_or_none()
    if req is None:
        return None

    events = await _get_events_for_request(db, request_id)
    return {
        "request": build_request_detail(req),
        "events": build_event_group(request_id, events),
    }


async def get_project_events(
    db: AsyncSession, project_id: str, user: User,
    action_type: str | None = None,
    specialist_agent: str | None = None,
    event_type: str | None = None,
    event_category: str | None = None,
    status: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> list[ExecutionEvent] | None:
    """List events for a project with optional filters."""
    project = await _get_project_for_user(db, project_id, user)
    if project is None:
        return None

    query = select(ExecutionEvent).where(ExecutionEvent.project_id == project_id)
    if action_type:
        query = query.where(ExecutionEvent.action_type == action_type)
    if specialist_agent:
        query = query.where(ExecutionEvent.specialist_agent == specialist_agent)
    if event_type:
        query = query.where(ExecutionEvent.event_type == event_type)
    if event_category:
        query = query.where(ExecutionEvent.event_category == event_category)
    if status:
        query = query.where(ExecutionEvent.event_status == status)

    query = query.order_by(ExecutionEvent.created_at.desc()).limit(limit).offset(offset)
    result = await db.execute(query)
    return list(result.scalars().all())


async def get_event_detail(
    db: AsyncSession, event_id: str, user: User,
) -> ExecutionEvent | None:
    """Get a single event, verifying ownership through project."""
    result = await db.execute(
        select(ExecutionEvent)
        .join(Project, ExecutionEvent.project_id == Project.id)
        .where(ExecutionEvent.id == event_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


async def get_project_metrics(
    db: AsyncSession, project_id: str, user: User,
) -> dict | None:
    """Get aggregate metrics for a project."""
    project = await _get_project_for_user(db, project_id, user)
    if project is None:
        return None

    requests = await _get_requests(db, project_id)
    events = await _get_events(db, project_id)
    return build_project_metrics(requests, events)


async def _get_requests(db: AsyncSession, project_id: str) -> list[AgentExecutionRequest]:
    result = await db.execute(
        select(AgentExecutionRequest)
        .where(AgentExecutionRequest.project_id == project_id)
        .order_by(AgentExecutionRequest.created_at.desc())
    )
    return list(result.scalars().all())


async def _get_events(db: AsyncSession, project_id: str) -> list[ExecutionEvent]:
    result = await db.execute(
        select(ExecutionEvent)
        .where(ExecutionEvent.project_id == project_id)
        .order_by(ExecutionEvent.created_at.asc())
    )
    return list(result.scalars().all())


async def _get_events_for_request(db: AsyncSession, request_id: str) -> list[ExecutionEvent]:
    result = await db.execute(
        select(ExecutionEvent)
        .where(ExecutionEvent.agent_execution_request_id == request_id)
        .order_by(ExecutionEvent.created_at.asc())
    )
    return list(result.scalars().all())
