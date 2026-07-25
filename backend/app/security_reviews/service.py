"""Security review artifact business logic."""

import json
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.security_review_agent import SecurityReviewLLMProvider, run_security_review_agent
from app.agents.security_review_prompts import SECURITY_REVIEW_PROMPT_VERSION
from app.models import (
    AuditLog,
    DesignArtifact,
    PlanningDraft,
    Project,
    SecurityReviewArtifact,
    User,
)
from app.security_reviews.gate import evaluate_security_gate


async def _get_project_for_user(
    db: AsyncSession, project_id: str, user: User
) -> Project | None:
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


async def _get_design_artifact_for_user(
    db: AsyncSession, artifact_id: str, user: User
) -> DesignArtifact | None:
    """Return a design artifact only if its project is owned by user."""
    result = await db.execute(
        select(DesignArtifact)
        .join(Project, DesignArtifact.project_id == Project.id)
        .where(DesignArtifact.id == artifact_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


async def get_review_for_user(
    db: AsyncSession, review_id: str, user: User
) -> SecurityReviewArtifact | None:
    """Return a security review artifact only if its project is owned by user."""
    result = await db.execute(
        select(SecurityReviewArtifact)
        .join(Project, SecurityReviewArtifact.project_id == Project.id)
        .where(SecurityReviewArtifact.id == review_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


async def generate_security_review(
    db: AsyncSession,
    artifact_id: str,
    title: str,
    user: User,
    provider: SecurityReviewLLMProvider,
    provider_name: str,
    model_name: str,
) -> SecurityReviewArtifact | None:
    """Generate a security review from an approved design artifact.

    Returns None if design artifact is not found/not owned by user.
    Raises ValueError if artifact is not approved.
    """
    design_artifact = await _get_design_artifact_for_user(db, artifact_id, user)
    if design_artifact is None:
        return None

    if design_artifact.status != "approved":
        raise ValueError(
            f"Design artifact must be approved to generate a security review. "
            f"Current status: '{design_artifact.status}'"
        )

    design_output = json.loads(design_artifact.output_json) if design_artifact.output_json else {}

    # Get planning output if available
    planning_output = None
    planning_draft_id = design_artifact.planning_draft_id
    if planning_draft_id:
        result = await db.execute(
            select(PlanningDraft).where(PlanningDraft.id == planning_draft_id)
        )
        draft = result.scalar_one_or_none()
        if draft and draft.output_json:
            planning_output = json.loads(draft.output_json)

    # Get project for context
    project = await _get_project_for_user(db, design_artifact.project_id, user)

    agent_result = await run_security_review_agent(
        provider=provider,
        project_name=project.name if project else "Unknown",
        project_description=project.description if project else None,
        planning_output=planning_output,
        design_output=design_output,
    )

    if agent_result.success and agent_result.output:
        gate = evaluate_security_gate(agent_result.output)
        review = SecurityReviewArtifact(
            project_id=design_artifact.project_id,
            design_artifact_id=artifact_id,
            planning_draft_id=planning_draft_id,
            owner_id=user.id,
            title=title.strip(),
            status="generated",
            gate_result=gate.value,
            overall_risk=agent_result.output.risk_assessment.overall_risk.value,
            output_json=json.dumps(agent_result.output.model_dump()),
            llm_provider=provider_name,
            llm_model=model_name,
            prompt_version=agent_result.prompt_version,
        )
    else:
        review = SecurityReviewArtifact(
            project_id=design_artifact.project_id,
            design_artifact_id=artifact_id,
            planning_draft_id=planning_draft_id,
            owner_id=user.id,
            title=title.strip(),
            status="failed",
            error_message=agent_result.error_message or "Unknown error",
            llm_provider=provider_name,
            llm_model=model_name,
            prompt_version=agent_result.prompt_version,
        )

    db.add(review)
    await db.flush()

    action = "created" if review.status == "generated" else "failed"
    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=design_artifact.project_id,
        entity_type="security_review",
        entity_id=review.id,
        action=action,
        metadata_json=json.dumps({
            "title": review.title,
            "design_artifact_id": artifact_id,
            "planning_draft_id": planning_draft_id,
            "prompt_version": review.prompt_version,
            "llm_provider": review.llm_provider,
            "llm_model": review.llm_model,
            "gate_result": review.gate_result,
            "overall_risk": review.overall_risk,
        }),
    ))
    await db.commit()
    await db.refresh(review)
    return review


async def list_security_reviews(
    db: AsyncSession, project_id: str, user: User
) -> list[SecurityReviewArtifact] | None:
    """List security reviews for a project owned by user."""
    project = await _get_project_for_user(db, project_id, user)
    if project is None:
        return None
    result = await db.execute(
        select(SecurityReviewArtifact)
        .where(SecurityReviewArtifact.project_id == project_id)
        .order_by(SecurityReviewArtifact.created_at.desc())
    )
    return list(result.scalars().all())


async def approve_review(
    db: AsyncSession, review: SecurityReviewArtifact, user: User
) -> SecurityReviewArtifact:
    """Approve a generated security review artifact."""
    review.status = "approved"
    review.approved_at = datetime.now(timezone.utc)

    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=review.project_id,
        entity_type="security_review",
        entity_id=review.id,
        action="approved",
        metadata_json=json.dumps({"title": review.title, "gate_result": review.gate_result}),
    ))
    await db.commit()
    await db.refresh(review)
    return review


async def reject_review(
    db: AsyncSession, review: SecurityReviewArtifact, user: User
) -> SecurityReviewArtifact:
    """Reject a generated security review artifact."""
    review.status = "rejected"
    review.rejected_at = datetime.now(timezone.utc)

    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=review.project_id,
        entity_type="security_review",
        entity_id=review.id,
        action="rejected",
        metadata_json=json.dumps({"title": review.title}),
    ))
    await db.commit()
    await db.refresh(review)
    return review
