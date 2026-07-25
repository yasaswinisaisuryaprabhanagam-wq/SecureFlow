"""Planning draft business logic."""

import json
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.llm_provider import PlanningLLMProvider
from app.agents.planning_agent import run_planning_agent
from app.agents.planning_prompts import PROMPT_VERSION
from app.models import AuditLog, PlanningDraft, Project, User


async def _get_project_for_user(
    db: AsyncSession, project_id: str, user: User
) -> Project | None:
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


async def get_draft_for_user(
    db: AsyncSession, draft_id: str, user: User
) -> PlanningDraft | None:
    """Return a planning draft only if its project is owned by user."""
    result = await db.execute(
        select(PlanningDraft)
        .join(Project, PlanningDraft.project_id == Project.id)
        .where(PlanningDraft.id == draft_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


async def generate_planning_draft(
    db: AsyncSession,
    project_id: str,
    title: str,
    idea: str,
    user: User,
    provider: PlanningLLMProvider,
    provider_name: str,
    model_name: str,
) -> PlanningDraft | None:
    """Generate a planning draft using the Planning Agent.

    Returns None if the project is not found/not owned by user.
    """
    project = await _get_project_for_user(db, project_id, user)
    if project is None:
        return None

    result = await run_planning_agent(
        provider=provider,
        project_name=project.name,
        project_description=project.description,
        idea=idea,
    )

    if result.success and result.output:
        draft = PlanningDraft(
            project_id=project_id,
            owner_id=user.id,
            title=title.strip(),
            input_text=idea.strip(),
            status="generated",
            output_json=json.dumps(result.output.model_dump()),
            llm_provider=provider_name,
            llm_model=model_name,
            prompt_version=result.prompt_version,
        )
    else:
        draft = PlanningDraft(
            project_id=project_id,
            owner_id=user.id,
            title=title.strip(),
            input_text=idea.strip(),
            status="failed",
            error_message=result.error_message or "Unknown error",
            llm_provider=provider_name,
            llm_model=model_name,
            prompt_version=result.prompt_version,
        )

    db.add(draft)
    await db.flush()

    action = "created" if draft.status == "generated" else "failed"
    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=project_id,
        entity_type="planning_draft",
        entity_id=draft.id,
        action=action,
        metadata_json=json.dumps({
            "title": draft.title,
            "prompt_version": draft.prompt_version,
            "llm_provider": draft.llm_provider,
            "llm_model": draft.llm_model,
        }),
    ))
    await db.commit()
    await db.refresh(draft)
    return draft


async def list_planning_drafts(
    db: AsyncSession, project_id: str, user: User
) -> list[PlanningDraft] | None:
    """List planning drafts for a project owned by user."""
    project = await _get_project_for_user(db, project_id, user)
    if project is None:
        return None
    result = await db.execute(
        select(PlanningDraft)
        .where(PlanningDraft.project_id == project_id)
        .order_by(PlanningDraft.created_at.desc())
    )
    return list(result.scalars().all())


async def approve_draft(
    db: AsyncSession, draft: PlanningDraft, user: User
) -> PlanningDraft:
    """Approve a generated planning draft."""
    draft.status = "approved"
    draft.approved_at = datetime.now(timezone.utc)

    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=draft.project_id,
        entity_type="planning_draft",
        entity_id=draft.id,
        action="approved",
        metadata_json=json.dumps({"title": draft.title}),
    ))
    await db.commit()
    await db.refresh(draft)
    return draft


async def reject_draft(
    db: AsyncSession, draft: PlanningDraft, user: User
) -> PlanningDraft:
    """Reject a generated planning draft."""
    draft.status = "rejected"
    draft.rejected_at = datetime.now(timezone.utc)

    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=draft.project_id,
        entity_type="planning_draft",
        entity_id=draft.id,
        action="rejected",
        metadata_json=json.dumps({"title": draft.title}),
    ))
    await db.commit()
    await db.refresh(draft)
    return draft
