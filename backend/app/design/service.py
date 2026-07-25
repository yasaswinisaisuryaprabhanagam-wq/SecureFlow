"""Design artifact business logic."""

import json
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.design_agent import DesignLLMProvider, run_design_agent
from app.agents.design_prompts import DESIGN_PROMPT_VERSION
from app.models import AuditLog, DesignArtifact, PlanningDraft, Project, User


async def _get_project_for_user(
    db: AsyncSession, project_id: str, user: User
) -> Project | None:
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


async def _get_planning_draft_for_user(
    db: AsyncSession, draft_id: str, user: User
) -> PlanningDraft | None:
    """Return a planning draft only if its project is owned by user."""
    result = await db.execute(
        select(PlanningDraft)
        .join(Project, PlanningDraft.project_id == Project.id)
        .where(PlanningDraft.id == draft_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


async def get_artifact_for_user(
    db: AsyncSession, artifact_id: str, user: User
) -> DesignArtifact | None:
    """Return a design artifact only if its project is owned by user."""
    result = await db.execute(
        select(DesignArtifact)
        .join(Project, DesignArtifact.project_id == Project.id)
        .where(DesignArtifact.id == artifact_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


async def generate_design_artifact(
    db: AsyncSession,
    draft_id: str,
    title: str,
    user: User,
    provider: DesignLLMProvider,
    provider_name: str,
    model_name: str,
) -> DesignArtifact | None:
    """Generate a design artifact from an approved planning draft.

    Returns None if the planning draft is not found/not owned by user.
    Raises ValueError if draft is not approved.
    """
    draft = await _get_planning_draft_for_user(db, draft_id, user)
    if draft is None:
        return None

    if draft.status != "approved":
        raise ValueError(
            f"Planning draft must be approved to generate a design. Current status: '{draft.status}'"
        )

    planning_output = json.loads(draft.output_json) if draft.output_json else {}

    # Get project for context
    project = await _get_project_for_user(db, draft.project_id, user)

    result = await run_design_agent(
        provider=provider,
        project_name=project.name if project else "Unknown",
        project_description=project.description if project else None,
        planning_output=planning_output,
    )

    if result.success and result.output:
        artifact = DesignArtifact(
            project_id=draft.project_id,
            planning_draft_id=draft_id,
            owner_id=user.id,
            title=title.strip(),
            status="generated",
            output_json=json.dumps(result.output.model_dump()),
            llm_provider=provider_name,
            llm_model=model_name,
            prompt_version=result.prompt_version,
        )
    else:
        artifact = DesignArtifact(
            project_id=draft.project_id,
            planning_draft_id=draft_id,
            owner_id=user.id,
            title=title.strip(),
            status="failed",
            error_message=result.error_message or "Unknown error",
            llm_provider=provider_name,
            llm_model=model_name,
            prompt_version=result.prompt_version,
        )

    db.add(artifact)
    await db.flush()

    action = "created" if artifact.status == "generated" else "failed"
    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=draft.project_id,
        entity_type="design_artifact",
        entity_id=artifact.id,
        action=action,
        metadata_json=json.dumps({
            "title": artifact.title,
            "planning_draft_id": draft_id,
            "prompt_version": artifact.prompt_version,
            "llm_provider": artifact.llm_provider,
            "llm_model": artifact.llm_model,
        }),
    ))
    await db.commit()
    await db.refresh(artifact)
    return artifact


async def list_design_artifacts(
    db: AsyncSession, project_id: str, user: User
) -> list[DesignArtifact] | None:
    """List design artifacts for a project owned by user."""
    project = await _get_project_for_user(db, project_id, user)
    if project is None:
        return None
    result = await db.execute(
        select(DesignArtifact)
        .where(DesignArtifact.project_id == project_id)
        .order_by(DesignArtifact.created_at.desc())
    )
    return list(result.scalars().all())


async def approve_artifact(
    db: AsyncSession, artifact: DesignArtifact, user: User
) -> DesignArtifact:
    """Approve a generated design artifact."""
    artifact.status = "approved"
    artifact.approved_at = datetime.now(timezone.utc)

    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=artifact.project_id,
        entity_type="design_artifact",
        entity_id=artifact.id,
        action="approved",
        metadata_json=json.dumps({"title": artifact.title}),
    ))
    await db.commit()
    await db.refresh(artifact)
    return artifact


async def reject_artifact(
    db: AsyncSession, artifact: DesignArtifact, user: User
) -> DesignArtifact:
    """Reject a generated design artifact."""
    artifact.status = "rejected"
    artifact.rejected_at = datetime.now(timezone.utc)

    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=artifact.project_id,
        entity_type="design_artifact",
        entity_id=artifact.id,
        action="rejected",
        metadata_json=json.dumps({"title": artifact.title}),
    ))
    await db.commit()
    await db.refresh(artifact)
    return artifact
