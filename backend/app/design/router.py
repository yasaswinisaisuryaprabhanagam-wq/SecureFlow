"""Design artifact API endpoints."""

import json

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.design.schemas import (
    DesignArtifactListItem,
    DesignArtifactResponse,
    GenerateDesignRequest,
)
from app.design.service import (
    approve_artifact,
    generate_design_artifact,
    get_artifact_for_user,
    list_design_artifacts,
    reject_artifact,
)
from app.models import User
from app.security.dependencies import get_current_user


def _get_design_provider():
    """Build the design LLM provider from config."""
    if settings.llm_provider == "mock":
        from app.agents.llm_provider import MockDesignLLMProvider
        return MockDesignLLMProvider()
    else:
        from app.agents.llm_provider import OpenAICompatibleDesignLLMProvider
        return OpenAICompatibleDesignLLMProvider(
            base_url=settings.llm_base_url,
            api_key=settings.llm_api_key,
            model=settings.llm_model,
            timeout=settings.llm_timeout_seconds,
        )


router = APIRouter(tags=["design"])


def _artifact_to_response(artifact) -> DesignArtifactResponse:
    """Convert a DesignArtifact model to response schema."""
    output = None
    if artifact.output_json:
        output = json.loads(artifact.output_json)
    return DesignArtifactResponse(
        id=artifact.id,
        project_id=artifact.project_id,
        planning_draft_id=artifact.planning_draft_id,
        title=artifact.title,
        status=artifact.status,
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
    "/api/planning-drafts/{draft_id}/design-artifacts/generate",
    response_model=DesignArtifactResponse,
    status_code=status.HTTP_201_CREATED,
)
async def generate_artifact(
    draft_id: str,
    data: GenerateDesignRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DesignArtifactResponse:
    provider = _get_design_provider()
    provider_name = settings.llm_provider
    model_name = settings.llm_model

    try:
        artifact = await generate_design_artifact(
            db=db,
            draft_id=draft_id,
            title=data.title,
            user=current_user,
            provider=provider,
            provider_name=provider_name,
            model_name=model_name,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    if artifact is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Planning draft not found"
        )
    return _artifact_to_response(artifact)


@router.get(
    "/api/projects/{project_id}/design-artifacts",
    response_model=list[DesignArtifactListItem],
)
async def list_artifacts(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[DesignArtifactListItem]:
    artifacts = await list_design_artifacts(db, project_id, current_user)
    if artifacts is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
        )
    return [DesignArtifactListItem.model_validate(a) for a in artifacts]


@router.get(
    "/api/design-artifacts/{artifact_id}",
    response_model=DesignArtifactResponse,
)
async def get_artifact(
    artifact_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DesignArtifactResponse:
    artifact = await get_artifact_for_user(db, artifact_id, current_user)
    if artifact is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Design artifact not found"
        )
    return _artifact_to_response(artifact)


@router.post(
    "/api/design-artifacts/{artifact_id}/approve",
    response_model=DesignArtifactResponse,
)
async def approve(
    artifact_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DesignArtifactResponse:
    artifact = await get_artifact_for_user(db, artifact_id, current_user)
    if artifact is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Design artifact not found"
        )
    if artifact.status != "generated":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot approve artifact with status '{artifact.status}'. Only 'generated' artifacts can be approved.",
        )
    artifact = await approve_artifact(db, artifact, current_user)
    return _artifact_to_response(artifact)


@router.post(
    "/api/design-artifacts/{artifact_id}/reject",
    response_model=DesignArtifactResponse,
)
async def reject(
    artifact_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DesignArtifactResponse:
    artifact = await get_artifact_for_user(db, artifact_id, current_user)
    if artifact is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Design artifact not found"
        )
    if artifact.status != "generated":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot reject artifact with status '{artifact.status}'. Only 'generated' artifacts can be rejected.",
        )
    artifact = await reject_artifact(db, artifact, current_user)
    return _artifact_to_response(artifact)
