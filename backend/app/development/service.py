"""Development plan artifact business logic."""

import json
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.development_agent import DevelopmentLLMProvider, run_development_agent
from app.agents.development_prompts import DEVELOPMENT_PROMPT_VERSION
from app.development.readiness import evaluate_development_readiness
from app.models import (
    AuditLog,
    DesignArtifact,
    DevelopmentPlanArtifact,
    PlanningDraft,
    Project,
    SecurityReviewArtifact,
    User,
)


async def _get_project_for_user(
    db: AsyncSession, project_id: str, user: User
) -> Project | None:
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


async def _get_security_review_for_user(
    db: AsyncSession, review_id: str, user: User
) -> SecurityReviewArtifact | None:
    """Return a security review only if its project is owned by user."""
    result = await db.execute(
        select(SecurityReviewArtifact)
        .join(Project, SecurityReviewArtifact.project_id == Project.id)
        .where(SecurityReviewArtifact.id == review_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


async def get_plan_for_user(
    db: AsyncSession, plan_id: str, user: User
) -> DevelopmentPlanArtifact | None:
    """Return a development plan only if its project is owned by user."""
    result = await db.execute(
        select(DevelopmentPlanArtifact)
        .join(Project, DevelopmentPlanArtifact.project_id == Project.id)
        .where(DevelopmentPlanArtifact.id == plan_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


async def generate_development_plan(
    db: AsyncSession,
    review_id: str,
    title: str,
    user: User,
    provider: DevelopmentLLMProvider,
    provider_name: str,
    model_name: str,
) -> DevelopmentPlanArtifact | None:
    """Generate a development plan from an approved security review.

    Returns None if security review not found/not owned.
    Raises ValueError for invalid preconditions.
    """
    security_review = await _get_security_review_for_user(db, review_id, user)
    if security_review is None:
        return None

    if security_review.status != "approved":
        raise ValueError(
            f"Security review must be approved to generate a development plan. "
            f"Current status: '{security_review.status}'"
        )

    # Load related artifacts
    design_result = await db.execute(
        select(DesignArtifact).where(DesignArtifact.id == security_review.design_artifact_id)
    )
    design_artifact = design_result.scalar_one_or_none()
    if design_artifact is None:
        raise ValueError("Related design artifact not found")

    planning_result = await db.execute(
        select(PlanningDraft).where(PlanningDraft.id == design_artifact.planning_draft_id)
    )
    planning_draft = planning_result.scalar_one_or_none()
    if planning_draft is None:
        raise ValueError("Related planning draft not found")

    # Evaluate readiness deterministically
    readiness = evaluate_development_readiness(planning_draft, design_artifact, security_review)

    if not readiness.allows_generation:
        raise ValueError(
            f"Development plan generation blocked. Readiness: '{readiness.status.value}'. "
            f"Reason: {readiness.reason}"
        )

    # Get project for context
    project = await _get_project_for_user(db, security_review.project_id, user)

    planning_output = json.loads(planning_draft.output_json) if planning_draft.output_json else {}
    design_output = json.loads(design_artifact.output_json) if design_artifact.output_json else {}
    security_review_output = json.loads(security_review.output_json) if security_review.output_json else {}

    agent_result = await run_development_agent(
        provider=provider,
        project_name=project.name if project else "Unknown",
        project_description=project.description if project else None,
        planning_output=planning_output,
        design_output=design_output,
        security_review_output=security_review_output,
        security_gate_result=security_review.gate_result or "unknown",
    )

    if agent_result.success and agent_result.output:
        plan = DevelopmentPlanArtifact(
            project_id=security_review.project_id,
            planning_draft_id=design_artifact.planning_draft_id,
            design_artifact_id=security_review.design_artifact_id,
            security_review_id=review_id,
            owner_id=user.id,
            title=title.strip(),
            status="generated",
            readiness_result=readiness.status.value,
            security_gate_result=security_review.gate_result,
            output_json=json.dumps(agent_result.output.model_dump()),
            llm_provider=provider_name,
            llm_model=model_name,
            prompt_version=agent_result.prompt_version,
        )
    else:
        plan = DevelopmentPlanArtifact(
            project_id=security_review.project_id,
            planning_draft_id=design_artifact.planning_draft_id,
            design_artifact_id=security_review.design_artifact_id,
            security_review_id=review_id,
            owner_id=user.id,
            title=title.strip(),
            status="failed",
            readiness_result=readiness.status.value,
            security_gate_result=security_review.gate_result,
            error_message=agent_result.error_message or "Unknown error",
            llm_provider=provider_name,
            llm_model=model_name,
            prompt_version=agent_result.prompt_version,
        )

    db.add(plan)
    await db.flush()

    action = "created" if plan.status == "generated" else "failed"
    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=security_review.project_id,
        entity_type="development_plan",
        entity_id=plan.id,
        action=action,
        metadata_json=json.dumps({
            "title": plan.title,
            "security_review_id": review_id,
            "design_artifact_id": security_review.design_artifact_id,
            "planning_draft_id": design_artifact.planning_draft_id,
            "prompt_version": plan.prompt_version,
            "llm_provider": plan.llm_provider,
            "llm_model": plan.llm_model,
            "readiness_result": plan.readiness_result,
            "security_gate_result": plan.security_gate_result,
        }),
    ))
    await db.commit()
    await db.refresh(plan)
    return plan


async def list_development_plans(
    db: AsyncSession, project_id: str, user: User
) -> list[DevelopmentPlanArtifact] | None:
    """List development plans for a project owned by user."""
    project = await _get_project_for_user(db, project_id, user)
    if project is None:
        return None
    result = await db.execute(
        select(DevelopmentPlanArtifact)
        .where(DevelopmentPlanArtifact.project_id == project_id)
        .order_by(DevelopmentPlanArtifact.created_at.desc())
    )
    return list(result.scalars().all())


async def approve_plan(
    db: AsyncSession, plan: DevelopmentPlanArtifact, user: User
) -> DevelopmentPlanArtifact:
    """Approve a generated development plan."""
    plan.status = "approved"
    plan.approved_at = datetime.now(timezone.utc)

    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=plan.project_id,
        entity_type="development_plan",
        entity_id=plan.id,
        action="approved",
        metadata_json=json.dumps({
            "title": plan.title,
            "readiness_result": plan.readiness_result,
            "security_gate_result": plan.security_gate_result,
        }),
    ))
    await db.commit()
    await db.refresh(plan)
    return plan


async def reject_plan(
    db: AsyncSession, plan: DevelopmentPlanArtifact, user: User
) -> DevelopmentPlanArtifact:
    """Reject a generated development plan."""
    plan.status = "rejected"
    plan.rejected_at = datetime.now(timezone.utc)

    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=plan.project_id,
        entity_type="development_plan",
        entity_id=plan.id,
        action="rejected",
        metadata_json=json.dumps({"title": plan.title}),
    ))
    await db.commit()
    await db.refresh(plan)
    return plan
