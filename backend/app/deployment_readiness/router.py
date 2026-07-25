"""Deployment readiness artifact API endpoints."""

import json

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models import User
from app.security.dependencies import get_current_user
from app.deployment_readiness.schemas import (
    GenerateDeploymentReadinessRequest,
    DeploymentReadinessArtifactResponse,
    DeploymentReadinessListItem,
)
from app.deployment_readiness.service import (
    approve_deployment_readiness,
    generate_deployment_readiness,
    get_deployment_readiness_for_user,
    list_deployment_readiness,
    reject_deployment_readiness,
)


def _get_deployment_readiness_provider():
    """Build the deployment readiness LLM provider from config."""
    if settings.llm_provider == "mock":
        from app.agents.llm_provider import MockDeploymentReadinessLLMProvider
        return MockDeploymentReadinessLLMProvider()
    else:
        from app.agents.llm_provider import OpenAICompatibleDeploymentReadinessLLMProvider
        return OpenAICompatibleDeploymentReadinessLLMProvider(
            base_url=settings.llm_base_url,
            api_key=settings.llm_api_key,
            model=settings.llm_model,
            timeout=settings.llm_timeout_seconds,
        )


router = APIRouter(tags=["deployment-readiness"])


def _artifact_to_response(artifact) -> DeploymentReadinessArtifactResponse:
    """Convert a DeploymentReadinessArtifact model to response schema."""
    output = None
    if artifact.output_json:
        output = json.loads(artifact.output_json)
    diff_summary = None
    if artifact.diff_summary_json:
        diff_summary = json.loads(artifact.diff_summary_json)
    deployment_focus = None
    if artifact.deployment_focus_json:
        deployment_focus = json.loads(artifact.deployment_focus_json)
    return DeploymentReadinessArtifactResponse(
        id=artifact.id,
        project_id=artifact.project_id,
        planning_draft_id=artifact.planning_draft_id,
        design_artifact_id=artifact.design_artifact_id,
        security_review_id=artifact.security_review_id,
        development_plan_id=artifact.development_plan_id,
        code_review_id=artifact.code_review_id,
        test_plan_id=artifact.test_plan_id,
        security_test_plan_id=artifact.security_test_plan_id,
        title=artifact.title,
        target_environment=artifact.target_environment,
        status=artifact.status,
        readiness_result=artifact.readiness_result,
        deployment_gate_result=artifact.deployment_gate_result,
        code_review_gate_result=artifact.code_review_gate_result,
        security_test_plan_gate_result=artifact.security_test_plan_gate_result,
        diff_hash=artifact.diff_hash,
        diff_summary=diff_summary,
        deployment_focus=deployment_focus,
        output=output,
        error_message=artifact.error_message,
        llm_provider=artifact.llm_provider,
        llm_model=artifact.llm_model,
        prompt_version=artifact.prompt_version,
        created_at=artifact.created_at,
        updated_at=artifact.updated_at,
        approved_at=artifact.approved_at,
        rejected_at=artifact.rejected_at,
    )


@router.post(
    "/api/security-test-plans/{security_test_plan_id}/deployment-readiness/generate",
    response_model=DeploymentReadinessArtifactResponse,
    status_code=status.HTTP_201_CREATED,
)
async def generate_deployment_readiness_endpoint(
    security_test_plan_id: str,
    request: GenerateDeploymentReadinessRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Generate a deployment readiness artifact from an approved security test plan."""
    provider = _get_deployment_readiness_provider()
    provider_name = settings.llm_provider
    model_name = settings.llm_model if settings.llm_provider != "mock" else "mock-deployment-readiness-model"

    try:
        artifact = await generate_deployment_readiness(
            db=db,
            security_test_plan_id=security_test_plan_id,
            title=request.title,
            target_environment=request.target_environment,
            release_notes=request.release_notes,
            diff_text=request.diff_text,
            user=current_user,
            provider=provider,
            provider_name=provider_name,
            model_name=model_name,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    if artifact is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Security test plan not found")

    return _artifact_to_response(artifact)


@router.get(
    "/api/projects/{project_id}/deployment-readiness",
    response_model=list[DeploymentReadinessListItem],
)
async def list_deployment_readiness_endpoint(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List deployment readiness artifacts for a project."""
    artifacts = await list_deployment_readiness(db, project_id, current_user)
    return [
        DeploymentReadinessListItem(
            id=a.id,
            project_id=a.project_id,
            security_test_plan_id=a.security_test_plan_id,
            title=a.title,
            target_environment=a.target_environment,
            status=a.status,
            readiness_result=a.readiness_result,
            deployment_gate_result=a.deployment_gate_result,
            code_review_gate_result=a.code_review_gate_result,
            security_test_plan_gate_result=a.security_test_plan_gate_result,
            diff_hash=a.diff_hash,
            created_at=a.created_at,
            updated_at=a.updated_at,
        )
        for a in artifacts
    ]


@router.get(
    "/api/deployment-readiness/{artifact_id}",
    response_model=DeploymentReadinessArtifactResponse,
)
async def get_deployment_readiness_endpoint(
    artifact_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get a specific deployment readiness artifact."""
    artifact = await get_deployment_readiness_for_user(db, artifact_id, current_user)
    if artifact is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deployment readiness artifact not found")
    return _artifact_to_response(artifact)


@router.post(
    "/api/deployment-readiness/{artifact_id}/approve",
    response_model=DeploymentReadinessArtifactResponse,
)
async def approve_deployment_readiness_endpoint(
    artifact_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Approve a generated deployment readiness artifact."""
    try:
        artifact = await approve_deployment_readiness(db, artifact_id, current_user)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    if artifact is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deployment readiness artifact not found")
    return _artifact_to_response(artifact)


@router.post(
    "/api/deployment-readiness/{artifact_id}/reject",
    response_model=DeploymentReadinessArtifactResponse,
)
async def reject_deployment_readiness_endpoint(
    artifact_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Reject a generated deployment readiness artifact."""
    try:
        artifact = await reject_deployment_readiness(db, artifact_id, current_user)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    if artifact is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deployment readiness artifact not found")
    return _artifact_to_response(artifact)
