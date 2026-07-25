"""Test plan artifact API endpoints."""

import json

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models import User
from app.security.dependencies import get_current_user
from app.test_plans.readiness import ReadinessStatus
from app.test_plans.schemas import (
    GenerateTestPlanRequest,
    TestPlanArtifactResponse,
    TestPlanListItem,
)
from app.test_plans.service import (
    approve_plan,
    generate_test_plan,
    get_plan_for_user,
    list_test_plans,
    reject_plan,
)


def _get_test_provider():
    """Build the test LLM provider from config."""
    if settings.llm_provider == "mock":
        from app.agents.llm_provider import MockTestLLMProvider
        return MockTestLLMProvider()
    else:
        from app.agents.llm_provider import OpenAICompatibleTestLLMProvider
        return OpenAICompatibleTestLLMProvider(
            base_url=settings.llm_base_url,
            api_key=settings.llm_api_key,
            model=settings.llm_model,
            timeout=settings.llm_timeout_seconds,
        )


router = APIRouter(tags=["test-plans"])


def _plan_to_response(plan) -> TestPlanArtifactResponse:
    """Convert a TestPlanArtifact model to response schema."""
    output = None
    if plan.output_json:
        output = json.loads(plan.output_json)
    diff_summary = None
    if plan.diff_summary_json:
        diff_summary = json.loads(plan.diff_summary_json)
    return TestPlanArtifactResponse(
        id=plan.id,
        project_id=plan.project_id,
        code_review_id=plan.code_review_id,
        development_plan_id=plan.development_plan_id,
        planning_draft_id=plan.planning_draft_id,
        design_artifact_id=plan.design_artifact_id,
        security_review_id=plan.security_review_id,
        title=plan.title,
        status=plan.status,
        readiness_result=plan.readiness_result,
        code_review_gate_result=plan.code_review_gate_result,
        diff_hash=plan.diff_hash,
        diff_summary=diff_summary,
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
    "/api/code-reviews/{review_id}/test-plans/generate",
    response_model=TestPlanArtifactResponse,
    status_code=status.HTTP_201_CREATED,
)
async def generate_plan(
    review_id: str,
    data: GenerateTestPlanRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TestPlanArtifactResponse:
    provider = _get_test_provider()
    provider_name = settings.llm_provider
    model_name = settings.llm_model

    try:
        plan = await generate_test_plan(
            db=db,
            review_id=review_id,
            title=data.title,
            diff_text=data.diff_text,
            user=current_user,
            provider=provider,
            provider_name=provider_name,
            model_name=model_name,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    if plan is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Code review not found"
        )
    return _plan_to_response(plan)


@router.get(
    "/api/projects/{project_id}/test-plans",
    response_model=list[TestPlanListItem],
)
async def list_plans(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[TestPlanListItem]:
    plans = await list_test_plans(db, project_id, current_user)
    if plans is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
        )
    return [TestPlanListItem.model_validate(p) for p in plans]


@router.get(
    "/api/test-plans/{plan_id}",
    response_model=TestPlanArtifactResponse,
)
async def get_plan(
    plan_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TestPlanArtifactResponse:
    plan = await get_plan_for_user(db, plan_id, current_user)
    if plan is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Test plan not found"
        )
    return _plan_to_response(plan)


@router.post(
    "/api/test-plans/{plan_id}/approve",
    response_model=TestPlanArtifactResponse,
)
async def approve(
    plan_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TestPlanArtifactResponse:
    plan = await get_plan_for_user(db, plan_id, current_user)
    if plan is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Test plan not found"
        )
    if plan.status != "generated":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot approve test plan with status '{plan.status}'. "
                   f"Only 'generated' test plans can be approved.",
        )
    # Only ready_for_test_authoring or conditional_ready can be approved
    if plan.readiness_result not in (
        ReadinessStatus.ready_for_test_authoring.value,
        ReadinessStatus.conditional_ready.value,
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot approve test plan with readiness '{plan.readiness_result}'. "
                   f"Only 'ready_for_test_authoring' or 'conditional_ready' plans can be approved.",
        )
    plan = await approve_plan(db, plan, current_user)
    return _plan_to_response(plan)


@router.post(
    "/api/test-plans/{plan_id}/reject",
    response_model=TestPlanArtifactResponse,
)
async def reject(
    plan_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TestPlanArtifactResponse:
    plan = await get_plan_for_user(db, plan_id, current_user)
    if plan is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Test plan not found"
        )
    if plan.status != "generated":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot reject test plan with status '{plan.status}'. "
                   f"Only 'generated' test plans can be rejected.",
        )
    plan = await reject_plan(db, plan, current_user)
    return _plan_to_response(plan)
