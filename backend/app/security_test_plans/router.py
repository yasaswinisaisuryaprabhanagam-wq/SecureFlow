"""Security test plan artifact API endpoints."""

import json

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models import User
from app.security.dependencies import get_current_user
from app.security_test_plans.schemas import (
    GenerateSecurityTestPlanRequest,
    SecurityTestPlanArtifactResponse,
    SecurityTestPlanListItem,
)
from app.security_test_plans.service import (
    approve_security_test_plan,
    generate_security_test_plan,
    get_security_test_plan_for_user,
    list_security_test_plans,
    reject_security_test_plan,
)


def _get_security_test_provider():
    """Build the security test LLM provider from config."""
    if settings.llm_provider == "mock":
        from app.agents.llm_provider import MockSecurityTestLLMProvider
        return MockSecurityTestLLMProvider()
    else:
        from app.agents.llm_provider import OpenAICompatibleSecurityTestLLMProvider
        return OpenAICompatibleSecurityTestLLMProvider(
            base_url=settings.llm_base_url,
            api_key=settings.llm_api_key,
            model=settings.llm_model,
            timeout=settings.llm_timeout_seconds,
        )


router = APIRouter(tags=["security-test-plans"])


def _plan_to_response(plan) -> SecurityTestPlanArtifactResponse:
    """Convert a SecurityTestPlanArtifact model to response schema."""
    output = None
    if plan.output_json:
        output = json.loads(plan.output_json)
    diff_summary = None
    if plan.diff_summary_json:
        diff_summary = json.loads(plan.diff_summary_json)
    security_focus = None
    if plan.security_focus_json:
        security_focus = json.loads(plan.security_focus_json)
    return SecurityTestPlanArtifactResponse(
        id=plan.id,
        project_id=plan.project_id,
        planning_draft_id=plan.planning_draft_id,
        design_artifact_id=plan.design_artifact_id,
        security_review_id=plan.security_review_id,
        development_plan_id=plan.development_plan_id,
        code_review_id=plan.code_review_id,
        test_plan_id=plan.test_plan_id,
        title=plan.title,
        status=plan.status,
        readiness_result=plan.readiness_result,
        plan_gate_result=plan.plan_gate_result,
        code_review_gate_result=plan.code_review_gate_result,
        diff_hash=plan.diff_hash,
        diff_summary=diff_summary,
        security_focus=security_focus,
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
    "/api/test-plans/{plan_id}/security-test-plans/generate",
    response_model=SecurityTestPlanArtifactResponse,
    status_code=status.HTTP_201_CREATED,
)
async def generate_security_test_plan_endpoint(
    plan_id: str,
    request: GenerateSecurityTestPlanRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Generate a security test plan from an approved test plan."""
    provider = _get_security_test_provider()
    provider_name = settings.llm_provider
    model_name = settings.llm_model if settings.llm_provider != "mock" else "mock-security-test-model"

    try:
        plan = await generate_security_test_plan(
            db=db,
            test_plan_id=plan_id,
            title=request.title,
            diff_text=request.diff_text,
            user=current_user,
            provider=provider,
            provider_name=provider_name,
            model_name=model_name,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    if plan is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Test plan not found")

    return _plan_to_response(plan)


@router.get(
    "/api/projects/{project_id}/security-test-plans",
    response_model=list[SecurityTestPlanListItem],
)
async def list_security_test_plans_endpoint(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List security test plans for a project."""
    plans = await list_security_test_plans(db, project_id, current_user)
    return [
        SecurityTestPlanListItem(
            id=p.id,
            project_id=p.project_id,
            code_review_id=p.code_review_id,
            test_plan_id=p.test_plan_id,
            title=p.title,
            status=p.status,
            readiness_result=p.readiness_result,
            plan_gate_result=p.plan_gate_result,
            code_review_gate_result=p.code_review_gate_result,
            diff_hash=p.diff_hash,
            created_at=p.created_at,
            updated_at=p.updated_at,
        )
        for p in plans
    ]


@router.get(
    "/api/security-test-plans/{security_test_plan_id}",
    response_model=SecurityTestPlanArtifactResponse,
)
async def get_security_test_plan_endpoint(
    security_test_plan_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get a specific security test plan."""
    plan = await get_security_test_plan_for_user(db, security_test_plan_id, current_user)
    if plan is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Security test plan not found")
    return _plan_to_response(plan)


@router.post(
    "/api/security-test-plans/{security_test_plan_id}/approve",
    response_model=SecurityTestPlanArtifactResponse,
)
async def approve_security_test_plan_endpoint(
    security_test_plan_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Approve a generated security test plan."""
    try:
        plan = await approve_security_test_plan(db, security_test_plan_id, current_user)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    if plan is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Security test plan not found")
    return _plan_to_response(plan)


@router.post(
    "/api/security-test-plans/{security_test_plan_id}/reject",
    response_model=SecurityTestPlanArtifactResponse,
)
async def reject_security_test_plan_endpoint(
    security_test_plan_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Reject a generated security test plan."""
    try:
        plan = await reject_security_test_plan(db, security_test_plan_id, current_user)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    if plan is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Security test plan not found")
    return _plan_to_response(plan)
