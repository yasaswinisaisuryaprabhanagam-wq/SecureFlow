"""Security review artifact API endpoints."""

import json

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models import User
from app.security.dependencies import get_current_user
from app.security_reviews.schemas import (
    GenerateSecurityReviewRequest,
    SecurityReviewArtifactResponse,
    SecurityReviewListItem,
)
from app.security_reviews.service import (
    approve_review,
    generate_security_review,
    get_review_for_user,
    list_security_reviews,
    reject_review,
)


def _get_security_review_provider():
    """Build the security review LLM provider from config."""
    if settings.llm_provider == "mock":
        from app.agents.llm_provider import MockSecurityReviewLLMProvider
        return MockSecurityReviewLLMProvider()
    else:
        from app.agents.llm_provider import OpenAICompatibleSecurityReviewLLMProvider
        return OpenAICompatibleSecurityReviewLLMProvider(
            base_url=settings.llm_base_url,
            api_key=settings.llm_api_key,
            model=settings.llm_model,
            timeout=settings.llm_timeout_seconds,
        )


router = APIRouter(tags=["security-reviews"])


def _review_to_response(review) -> SecurityReviewArtifactResponse:
    """Convert a SecurityReviewArtifact model to response schema."""
    output = None
    if review.output_json:
        output = json.loads(review.output_json)
    return SecurityReviewArtifactResponse(
        id=review.id,
        project_id=review.project_id,
        design_artifact_id=review.design_artifact_id,
        planning_draft_id=review.planning_draft_id,
        title=review.title,
        status=review.status,
        gate_result=review.gate_result,
        overall_risk=review.overall_risk,
        output=output,
        error_message=review.error_message,
        llm_provider=review.llm_provider,
        llm_model=review.llm_model,
        prompt_version=review.prompt_version,
        created_at=review.created_at,
        updated_at=review.updated_at,
        approved_at=review.approved_at,
        rejected_at=review.rejected_at,
    )


@router.post(
    "/api/design-artifacts/{artifact_id}/security-reviews/generate",
    response_model=SecurityReviewArtifactResponse,
    status_code=status.HTTP_201_CREATED,
)
async def generate_review(
    artifact_id: str,
    data: GenerateSecurityReviewRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SecurityReviewArtifactResponse:
    provider = _get_security_review_provider()
    provider_name = settings.llm_provider
    model_name = settings.llm_model

    try:
        review = await generate_security_review(
            db=db,
            artifact_id=artifact_id,
            title=data.title,
            user=current_user,
            provider=provider,
            provider_name=provider_name,
            model_name=model_name,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    if review is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Design artifact not found"
        )
    return _review_to_response(review)


@router.get(
    "/api/projects/{project_id}/security-reviews",
    response_model=list[SecurityReviewListItem],
)
async def list_reviews(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[SecurityReviewListItem]:
    reviews = await list_security_reviews(db, project_id, current_user)
    if reviews is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
        )
    return [SecurityReviewListItem.model_validate(r) for r in reviews]


@router.get(
    "/api/security-reviews/{review_id}",
    response_model=SecurityReviewArtifactResponse,
)
async def get_review(
    review_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SecurityReviewArtifactResponse:
    review = await get_review_for_user(db, review_id, current_user)
    if review is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Security review not found"
        )
    return _review_to_response(review)


@router.post(
    "/api/security-reviews/{review_id}/approve",
    response_model=SecurityReviewArtifactResponse,
)
async def approve(
    review_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SecurityReviewArtifactResponse:
    review = await get_review_for_user(db, review_id, current_user)
    if review is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Security review not found"
        )
    if review.status != "generated":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot approve review with status '{review.status}'. Only 'generated' reviews can be approved.",
        )
    if review.gate_result == "fail":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot approve a security review with gate result 'fail'. Blocker/high findings must be addressed first.",
        )
    review = await approve_review(db, review, current_user)
    return _review_to_response(review)


@router.post(
    "/api/security-reviews/{review_id}/reject",
    response_model=SecurityReviewArtifactResponse,
)
async def reject(
    review_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SecurityReviewArtifactResponse:
    review = await get_review_for_user(db, review_id, current_user)
    if review is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Security review not found"
        )
    if review.status != "generated":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot reject review with status '{review.status}'. Only 'generated' reviews can be rejected.",
        )
    review = await reject_review(db, review, current_user)
    return _review_to_response(review)
