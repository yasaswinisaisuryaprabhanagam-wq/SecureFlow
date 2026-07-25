"""Observability API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import User
from app.observability.schemas import (
    EventDetailResponse,
    EventListItem,
    MetricsResponse,
    ObservabilityResponse,
)
from app.observability.service import (
    get_event_detail,
    get_project_events,
    get_project_metrics,
    get_project_observability,
    get_request_timeline,
)
from app.observability.timeline import _safe_json
from app.security.dependencies import get_current_user

router = APIRouter(tags=["observability"])


@router.get(
    "/api/projects/{project_id}/agent-execution/observability",
    response_model=ObservabilityResponse,
)
async def get_observability(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    data = await get_project_observability(db, project_id, current_user)
    if data is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return data


@router.get(
    "/api/projects/{project_id}/agent-execution/requests/{request_id}/timeline",
)
async def get_timeline(
    project_id: str,
    request_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    data = await get_request_timeline(db, project_id, request_id, current_user)
    if data is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    return data


@router.get(
    "/api/projects/{project_id}/agent-execution/events",
    response_model=list[EventListItem],
)
async def list_events(
    project_id: str,
    action_type: str | None = Query(None),
    specialist_agent: str | None = Query(None),
    event_type: str | None = Query(None),
    event_category: str | None = Query(None),
    event_status: str | None = Query(None),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    events = await get_project_events(
        db, project_id, current_user,
        action_type=action_type,
        specialist_agent=specialist_agent,
        event_type=event_type,
        event_category=event_category,
        status=event_status,
        limit=limit,
        offset=offset,
    )
    if events is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return [
        EventListItem(
            event_id=e.id,
            agent_execution_request_id=e.agent_execution_request_id,
            event_type=e.event_type,
            event_category=e.event_category,
            event_status=e.event_status,
            action_type=e.action_type,
            specialist_agent=e.specialist_agent,
            target_stage=e.target_stage,
            message=e.message,
            created_at=e.created_at.isoformat() if e.created_at else None,
            duration_ms=e.duration_ms,
            attempt_number=e.attempt_number,
        )
        for e in events
    ]


@router.get(
    "/api/agent-execution/events/{event_id}",
    response_model=EventDetailResponse,
)
async def get_event(
    event_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ev = await get_event_detail(db, event_id, current_user)
    if ev is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    return EventDetailResponse(
        event_id=ev.id,
        project_id=ev.project_id,
        agent_execution_request_id=ev.agent_execution_request_id,
        event_type=ev.event_type,
        event_category=ev.event_category,
        event_status=ev.event_status,
        action_type=ev.action_type,
        specialist_agent=ev.specialist_agent,
        target_stage=ev.target_stage,
        message=ev.message,
        safe_details=_safe_json(ev.safe_details_json),
        created_at=ev.created_at.isoformat() if ev.created_at else None,
        duration_ms=ev.duration_ms,
        attempt_number=ev.attempt_number,
        is_retriable=ev.is_retriable,
    )


@router.get(
    "/api/projects/{project_id}/agent-execution/metrics",
    response_model=MetricsResponse,
)
async def get_metrics(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    data = await get_project_metrics(db, project_id, current_user)
    if data is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return data
