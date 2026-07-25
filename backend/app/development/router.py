"""Development plan artifact API endpoints."""

import json

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models import User
from app.security.dependencies import get_current_user
from app.development.schemas import (
    DevelopmentPlanArtifactResponse,
    DevelopmentPlanListItem,
    GenerateDevelopmentPlanRequest,
)
from app.development.service import (
    approve_plan,
    generate_development_plan,
    get_plan_for_user,
    list_development_plans,
    reject_plan,
)


def _get_development_provider():
    """Build the development LLM provider from config."""
    if settings.llm_provider == "mock":
        from app.agents.llm_provider import MockDevelopmentLLMProvider
        return MockDevelopmentLLMProvider()
    else:
        from app.agents.llm_provider import OpenAICompatibleDevelopmentLLMProvider
        return OpenAICompatibleDevelopmentLLMProvider(
            base_url=settings.llm_base_url,
            api_key=settings.llm_api_key,
            model=settings.llm_model,
            timeout=settings.llm_timeout_seconds,
        )


router = APIRouter(tags=["development-plans"])


def _plan_to_response(plan) -> DevelopmentPlanArtifactResponse:
    """Convert a DevelopmentPlanArtifact model to response schema."""
    output = None
    if plan.output_json:
        output = json.loads(plan.output_json)
    return DevelopmentPlanArtifactResponse(
        id=plan.id,
        project_id=plan.project_id,
        planning_draft_id=plan.planning_draft_id,
        design_artifact_id=plan.design_artifact_id,
        security_review_id=plan.security_review_id,
        title=plan.title,
        status=plan.status,
        readiness_result=plan.readiness_result,
        security_gate_result=plan.security_gate_result,
        output=output,
        error_message=plan.error_message,
        llm_provider=plan.llm_provider,
        llm_model=plan.llm_model,
        prompt_version=plan.prompt_version,
        created_at=plan.created_at,
        updated_at=plan.updated_at,
        approved_at=plan.approved_at,
        rejected_at=plan.rejected_at,
    )


@router.post(
    "/api/security-reviews/{review_id}/development-plans/generate",
    response_model=DevelopmentPlanArtifactResponse,
    status_code=status.HTTP_201_CREATED,
)
async def generate_plan(
    review_id: str,
    data: GenerateDevelopmentPlanRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DevelopmentPlanArtifactResponse:
    provider = _get_development_provider()
    provider_name = settings.llm_provider
    model_name = settings.llm_model

    try:
        plan = await generate_development_plan(
            db=db,
            review_id=review_id,
            title=data.title,
            user=current_user,
            provider=provider,
            provider_name=provider_name,
            model_name=model_name,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    if plan is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Security review not found"
        )
    return _plan_to_response(plan)


@router.get(
    "/api/projects/{project_id}/development-plans",
    response_model=list[DevelopmentPlanListItem],
)
async def list_plans(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[DevelopmentPlanListItem]:
    plans = await list_development_plans(db, project_id, current_user)
    if plans is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
        )
    return [DevelopmentPlanListItem.model_validate(p) for p in plans]


@router.get(
    "/api/development-plans/{plan_id}",
    response_model=DevelopmentPlanArtifactResponse,
)
async def get_plan(
    plan_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DevelopmentPlanArtifactResponse:
    plan = await get_plan_for_user(db, plan_id, current_user)
    if plan is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Development plan not found"
        )
    return _plan_to_response(plan)


@router.post(
    "/api/development-plans/{plan_id}/approve",
    response_model=DevelopmentPlanArtifactResponse,
)
async def approve(
    plan_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DevelopmentPlanArtifactResponse:
    plan = await get_plan_for_user(db, plan_id, current_user)
    if plan is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Development plan not found"
        )
    if plan.status != "generated":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot approve plan with status '{plan.status}'. Only 'generated' plans can be approved.",
        )
    plan = await approve_plan(db, plan, current_user)
    return _plan_to_response(plan)


@router.post(
    "/api/development-plans/{plan_id}/reject",
    response_model=DevelopmentPlanArtifactResponse,
)
async def reject(
    plan_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DevelopmentPlanArtifactResponse:
    plan = await get_plan_for_user(db, plan_id, current_user)
    if plan is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Development plan not found"
        )
    if plan.status != "generated":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot reject plan with status '{plan.status}'. Only 'generated' plans can be rejected.",
        )
    plan = await reject_plan(db, plan, current_user)
    return _plan_to_response(plan)
