"""Planning draft API endpoints."""

import json

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models import User
from app.planning.schemas import (
    GeneratePlanRequest,
    PlanningDraftListItem,
    PlanningDraftResponse,
)
from app.planning.service import (
    approve_draft,
    generate_planning_draft,
    get_draft_for_user,
    list_planning_drafts,
    reject_draft,
)
from app.security.dependencies import get_current_user


def _get_llm_provider():
    """Build the LLM provider from config."""
    if settings.llm_provider == "mock":
        from app.agents.llm_provider import MockPlanningLLMProvider

        return MockPlanningLLMProvider()
    else:
        from app.agents.llm_provider import OpenAICompatiblePlanningLLMProvider

        return OpenAICompatiblePlanningLLMProvider(
            base_url=settings.llm_base_url,
            api_key=settings.llm_api_key,
            model=settings.llm_model,
            timeout=settings.llm_timeout_seconds,
        )


router = APIRouter(tags=["planning"])


def _draft_to_response(draft) -> PlanningDraftResponse:
    """Convert a PlanningDraft model to response schema."""
    output = None
    if draft.output_json:
        output = json.loads(draft.output_json)
    return PlanningDraftResponse(
        id=draft.id,
        project_id=draft.project_id,
        title=draft.title,
        status=draft.status,
        output=output,
        error_message=draft.error_message,
        llm_provider=draft.llm_provider,
        llm_model=draft.llm_model,
        prompt_version=draft.prompt_version,
        created_at=draft.created_at,
        updated_at=draft.updated_at,
        approved_at=draft.approved_at,
        rejected_at=draft.rejected_at,
    )


@router.post(
    "/api/projects/{project_id}/planning-drafts/generate",
    response_model=PlanningDraftResponse,
    status_code=status.HTTP_201_CREATED,
)
async def generate_draft(
    project_id: str,
    data: GeneratePlanRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PlanningDraftResponse:
    provider = _get_llm_provider()
    provider_name = settings.llm_provider
    model_name = settings.llm_model

    draft = await generate_planning_draft(
        db=db,
        project_id=project_id,
        title=data.title,
        idea=data.idea,
        user=current_user,
        provider=provider,
        provider_name=provider_name,
        model_name=model_name,
    )
    if draft is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
        )
    return _draft_to_response(draft)


@router.get(
    "/api/projects/{project_id}/planning-drafts",
    response_model=list[PlanningDraftListItem],
)
async def list_drafts(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[PlanningDraftListItem]:
    drafts = await list_planning_drafts(db, project_id, current_user)
    if drafts is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
        )
    return [PlanningDraftListItem.model_validate(d) for d in drafts]


@router.get(
    "/api/planning-drafts/{draft_id}",
    response_model=PlanningDraftResponse,
)
async def get_draft(
    draft_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PlanningDraftResponse:
    draft = await get_draft_for_user(db, draft_id, current_user)
    if draft is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Planning draft not found"
        )
    return _draft_to_response(draft)


@router.post(
    "/api/planning-drafts/{draft_id}/approve",
    response_model=PlanningDraftResponse,
)
async def approve(
    draft_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PlanningDraftResponse:
    draft = await get_draft_for_user(db, draft_id, current_user)
    if draft is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Planning draft not found"
        )
    if draft.status != "generated":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot approve draft with status '{draft.status}'. Only 'generated' drafts can be approved.",
        )
    draft = await approve_draft(db, draft, current_user)
    return _draft_to_response(draft)


@router.post(
    "/api/planning-drafts/{draft_id}/reject",
    response_model=PlanningDraftResponse,
)
async def reject(
    draft_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PlanningDraftResponse:
    draft = await get_draft_for_user(db, draft_id, current_user)
    if draft is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Planning draft not found"
        )
    if draft.status != "generated":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot reject draft with status '{draft.status}'. Only 'generated' drafts can be rejected.",
        )
    draft = await reject_draft(db, draft, current_user)
    return _draft_to_response(draft)
