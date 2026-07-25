"""Code review artifact API endpoints."""

import json

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models import User
from app.security.dependencies import get_current_user
from app.code_reviews.schemas import (
    CodeReviewArtifactResponse,
    CodeReviewListItem,
    GenerateCodeReviewRequest,
)
from app.code_reviews.service import (
    approve_review,
    generate_code_review,
    get_review_for_user,
    list_code_reviews,
    reject_review,
)


def _get_code_review_provider():
    """Build the code review LLM provider from config."""
    if settings.llm_provider == "mock":
        from app.agents.llm_provider import MockCodeReviewLLMProvider
        return MockCodeReviewLLMProvider()
    else:
        from app.agents.llm_provider import OpenAICompatibleCodeReviewLLMProvider
        return OpenAICompatibleCodeReviewLLMProvider(
            base_url=settings.llm_base_url,
            api_key=settings.llm_api_key,
            model=settings.llm_model,
            timeout=settings.llm_timeout_seconds,
        )


router = APIRouter(tags=["code-reviews"])


def _review_to_response(review) -> CodeReviewArtifactResponse:
    """Convert a CodeReviewArtifact model to response schema."""
    output = None
    if review.output_json:
        output = json.loads(review.output_json)
    diff_summary = None
    if review.diff_summary_json:
        diff_summary = json.loads(review.diff_summary_json)
    return CodeReviewArtifactResponse(
        id=review.id,
        project_id=review.project_id,
        development_plan_id=review.development_plan_id,
        planning_draft_id=review.planning_draft_id,
        design_artifact_id=review.design_artifact_id,
        security_review_id=review.security_review_id,
        title=review.title,
        status=review.status,
        gate_result=review.gate_result,
        max_severity=review.max_severity,
        diff_hash=review.diff_hash,
        diff_summary=diff_summary,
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
    "/api/development-plans/{plan_id}/code-reviews/generate",
    response_model=CodeReviewArtifactResponse,
    status_code=status.HTTP_201_CREATED,
)
async def generate_review(
    plan_id: str,
    data: GenerateCodeReviewRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CodeReviewArtifactResponse:
    provider = _get_code_review_provider()
    provider_name = settings.llm_provider
    model_name = settings.llm_model

    try:
        review = await generate_code_review(
            db=db,
            plan_id=plan_id,
            title=data.title,
            diff_text=data.diff_text,
            user=current_user,
            provider=provider,
            provider_name=provider_name,
            model_name=model_name,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    if review is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Development plan not found"
        )
    return _review_to_response(review)


@router.get(
    "/api/projects/{project_id}/code-reviews",
    response_model=list[CodeReviewListItem],
)
async def list_reviews(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[CodeReviewListItem]:
    reviews = await list_code_reviews(db, project_id, current_user)
    if reviews is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
        )
    return [CodeReviewListItem.model_validate(r) for r in reviews]


@router.get(
    "/api/code-reviews/{review_id}",
    response_model=CodeReviewArtifactResponse,
)
async def get_review(
    review_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CodeReviewArtifactResponse:
    review = await get_review_for_user(db, review_id, current_user)
    if review is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Code review not found"
        )
    return _review_to_response(review)


@router.post(
    "/api/code-reviews/{review_id}/approve",
    response_model=CodeReviewArtifactResponse,
)
async def approve(
    review_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CodeReviewArtifactResponse:
    review = await get_review_for_user(db, review_id, current_user)
    if review is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Code review not found"
        )
    if review.status != "generated":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot approve review with status '{review.status}'. "
                   f"Only 'generated' reviews can be approved.",
        )
    if review.gate_result != "pass":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot approve review with gate result '{review.gate_result}'. "
                   f"Only reviews with gate result 'pass' can be approved.",
        )
    review = await approve_review(db, review, current_user)
    return _review_to_response(review)


@router.post(
    "/api/code-reviews/{review_id}/reject",
    response_model=CodeReviewArtifactResponse,
)
async def reject(
    review_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CodeReviewArtifactResponse:
    review = await get_review_for_user(db, review_id, current_user)
    if review is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Code review not found"
        )
    if review.status != "generated":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot reject review with status '{review.status}'. "
                   f"Only 'generated' reviews can be rejected.",
        )
    review = await reject_review(db, review, current_user)
    return _review_to_response(review)
