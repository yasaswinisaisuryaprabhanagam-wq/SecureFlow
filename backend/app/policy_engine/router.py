"""Policy engine API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import User
from app.policy_engine.schemas import (
    PolicyDecisionDetail,
    PolicyDecisionListItem,
    PolicyEvaluateRequest,
    PolicyEvaluateResponse,
    PolicyPostureResponse,
)
from app.policy_engine.service import (
    evaluate_project_policy,
    get_policy_decision_detail,
    get_project_policy_posture,
    list_policy_decisions,
)
from app.security.dependencies import get_current_user

router = APIRouter(tags=["policy"])


@router.get(
    "/api/projects/{project_id}/policy",
    response_model=PolicyPostureResponse,
)
async def get_policy_posture(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    data = await get_project_policy_posture(db, project_id, current_user)
    if data is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return data


@router.post(
    "/api/projects/{project_id}/policy/evaluate",
    response_model=PolicyEvaluateResponse,
    status_code=status.HTTP_200_OK,
)
async def evaluate_policy_endpoint(
    project_id: str,
    body: PolicyEvaluateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    data = await evaluate_project_policy(
        db, project_id, current_user,
        action_name=body.action_name,
        resource_type=body.resource_type,
        resource_id=body.resource_id,
        payload=body.payload,
    )
    if data is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return data


@router.get(
    "/api/projects/{project_id}/policy/decisions",
    response_model=list[PolicyDecisionListItem],
)
async def list_decisions(
    project_id: str,
    action_name: str | None = Query(None),
    resource_type: str | None = Query(None),
    effect: str | None = Query(None),
    decision_code: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    decisions = await list_policy_decisions(
        db, project_id, current_user,
        action_name=action_name,
        resource_type=resource_type,
        effect=effect,
        decision_code=decision_code,
        limit=limit,
        offset=offset,
    )
    if decisions is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return [PolicyDecisionListItem.model_validate(d) for d in decisions]


@router.get(
    "/api/policy/decisions/{decision_id}",
    response_model=PolicyDecisionDetail,
)
async def get_decision(
    decision_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    d = await get_policy_decision_detail(db, decision_id, current_user)
    if d is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Decision not found")
    return PolicyDecisionDetail.model_validate(d)
