"""Deployment execution governance service layer."""

import json
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    AuditLog, DeploymentExecutionHistory, DeploymentExecutionProposal,
    Project, ReleaseProposal, User,
)
from app.orchestration.chain import build_project_artifact_chain
from app.deployment_execution.eligibility import build_deployment_execution_eligibility


async def _get_project_for_user(db: AsyncSession, project_id: str, user: User):
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


async def _has_approved_release(db: AsyncSession, project_id: str) -> bool:
    result = await db.execute(
        select(ReleaseProposal.id).where(
            ReleaseProposal.project_id == project_id,
            ReleaseProposal.status.in_(["approved", "acknowledged"]),
        ).limit(1)
    )
    return result.scalar_one_or_none() is not None


def _audit(db, user_id, project_id, entity_id, action, metadata):
    safe = {k: v for k, v in metadata.items()
            if k not in ("api_key", "secret", "password", "token", "diff_text")}
    db.add(AuditLog(
        actor_user_id=user_id, project_id=project_id,
        entity_type="deployment_execution_governance", entity_id=entity_id,
        action=action, metadata_json=json.dumps(safe, default=str),
    ))


def _history(db, project_id, proposal_id, event_type, actor_id, message, details=None):
    db.add(DeploymentExecutionHistory(
        project_id=project_id, deployment_proposal_id=proposal_id,
        event_type=event_type, actor_user_id=actor_id,
        message=message[:500],
        safe_details_json=json.dumps(details, default=str) if details else None,
    ))


async def get_deployment_posture(db: AsyncSession, project_id: str, user: User) -> dict | None:
    project = await _get_project_for_user(db, project_id, user)
    if project is None:
        return None

    chain = await build_project_artifact_chain(project_id, user, db)
    approved_release = await _has_approved_release(db, project_id)
    elig = build_deployment_execution_eligibility(chain, approved_release)

    result = await db.execute(
        select(DeploymentExecutionProposal.status).where(
            DeploymentExecutionProposal.project_id == project_id)
    )
    statuses = [r[0] for r in result.all()]
    total = len(statuses)
    completed = statuses.count("completed")
    failed = statuses.count("failed")

    summary = f"Deployment eligibility: {elig.status}. {total} proposal(s), {completed} completed, {failed} failed."

    return {
        "project_id": project_id,
        "eligibility_status": elig.status,
        "blockers": elig.blockers,
        "warnings": elig.warnings,
        "safe_context": elig.safe_context,
        "total_proposals": total,
        "completed_count": completed,
        "failed_count": failed,
        "safe_summary": summary,
    }


async def propose_deployment(
    db: AsyncSession, project_id: str, user: User,
    title: str, target_environment: str, release_version: str,
    execution_mode: str, release_notes: str | None,
) -> DeploymentExecutionProposal | None:
    project = await _get_project_for_user(db, project_id, user)
    if project is None:
        return None

    chain = await build_project_artifact_chain(project_id, user, db)
    approved_release = await _has_approved_release(db, project_id)
    elig = build_deployment_execution_eligibility(chain, approved_release)

    status = "ready_for_approval" if elig.status == "eligible" else "proposed"

    proposal = DeploymentExecutionProposal(
        project_id=project_id, owner_id=user.id, title=title,
        status=status, release_version=release_version,
        target_environment=target_environment, execution_mode=execution_mode,
        eligibility_status=elig.status,
        eligibility_reasons_json=json.dumps(elig.reasons),
        blockers_json=json.dumps(elig.blockers) if elig.blockers else None,
        warnings_json=json.dumps(elig.warnings) if elig.warnings else None,
        safe_context_json=json.dumps(elig.safe_context),
        release_notes=release_notes,
    )
    db.add(proposal)
    await db.flush()

    _history(db, project_id, proposal.id, "proposed", user.id, f"Deployment proposal created: {title}")
    _audit(db, user.id, project_id, proposal.id, "created", {
        "title": title, "release_version": release_version,
        "target_environment": target_environment, "eligibility_status": elig.status,
    })

    await db.commit()
    await db.refresh(proposal)
    return proposal


async def approve_deployment(db: AsyncSession, proposal_id: str, user: User) -> DeploymentExecutionProposal | None:
    proposal = await _get_proposal_for_user(db, proposal_id, user)
    if proposal is None:
        return None
    if proposal.status not in ("proposed", "ready_for_approval"):
        raise ValueError(f"Cannot approve proposal with status '{proposal.status}'.")
    if proposal.eligibility_status != "eligible":
        raise ValueError(f"Cannot approve ineligible proposal (eligibility: {proposal.eligibility_status}).")

    proposal.status = "approved"
    proposal.approved_at = datetime.now(timezone.utc)
    proposal.approved_by_user_id = user.id

    _history(db, proposal.project_id, proposal.id, "approved", user.id, f"Deployment approved: {proposal.title}")
    _audit(db, user.id, proposal.project_id, proposal.id, "approved", {"title": proposal.title})
    await db.commit()
    await db.refresh(proposal)
    return proposal


async def reject_deployment(db: AsyncSession, proposal_id: str, reason: str | None, user: User) -> DeploymentExecutionProposal | None:
    proposal = await _get_proposal_for_user(db, proposal_id, user)
    if proposal is None:
        return None
    if proposal.status in ("completed", "failed", "cancelled", "rejected"):
        raise ValueError(f"Cannot reject proposal with status '{proposal.status}'.")

    proposal.status = "rejected"
    proposal.rejected_at = datetime.now(timezone.utc)
    proposal.rejected_by_user_id = user.id
    proposal.rejection_reason = (reason or "")[:2000]

    _history(db, proposal.project_id, proposal.id, "rejected", user.id, f"Deployment rejected: {(reason or 'no reason')[:200]}")
    _audit(db, user.id, proposal.project_id, proposal.id, "rejected", {"title": proposal.title, "reason": (reason or "")[:500]})
    await db.commit()
    await db.refresh(proposal)
    return proposal


async def queue_deployment(db: AsyncSession, proposal_id: str, user: User) -> DeploymentExecutionProposal | None:
    proposal = await _get_proposal_for_user(db, proposal_id, user)
    if proposal is None:
        return None
    if proposal.status != "approved":
        raise ValueError(f"Cannot queue proposal with status '{proposal.status}'. Must be approved first.")

    proposal.status = "queued"
    proposal.queued_at = datetime.now(timezone.utc)

    _history(db, proposal.project_id, proposal.id, "queued", user.id, f"Deployment queued: {proposal.title}")
    _audit(db, user.id, proposal.project_id, proposal.id, "queued", {"title": proposal.title})
    await db.commit()
    await db.refresh(proposal)
    return proposal


async def execute_deployment(db: AsyncSession, proposal_id: str, user: User) -> DeploymentExecutionProposal | None:
    proposal = await _get_proposal_for_user(db, proposal_id, user)
    if proposal is None:
        return None
    if proposal.status not in ("queued", "approved"):
        raise ValueError(f"Cannot execute proposal with status '{proposal.status}'.")

    # Mark executing
    proposal.status = "executing"
    proposal.executing_at = datetime.now(timezone.utc)
    _history(db, proposal.project_id, proposal.id, "executing", user.id, f"Deployment execution started: {proposal.title}")
    _audit(db, user.id, proposal.project_id, proposal.id, "started", {"title": proposal.title})

    # In this MVP, execution is a controlled governance record.
    # Mark completed (no actual deployment happens).
    proposal.status = "completed"
    proposal.completed_at = datetime.now(timezone.utc)
    _history(db, proposal.project_id, proposal.id, "completed", user.id, f"Deployment execution completed: {proposal.title}")
    _audit(db, user.id, proposal.project_id, proposal.id, "completed", {"title": proposal.title, "target_environment": proposal.target_environment})

    await db.commit()
    await db.refresh(proposal)
    return proposal


async def cancel_deployment(db: AsyncSession, proposal_id: str, user: User) -> DeploymentExecutionProposal | None:
    proposal = await _get_proposal_for_user(db, proposal_id, user)
    if proposal is None:
        return None
    if proposal.status in ("completed", "failed", "cancelled", "rejected"):
        raise ValueError(f"Cannot cancel proposal with status '{proposal.status}'.")

    proposal.status = "cancelled"
    proposal.cancelled_at = datetime.now(timezone.utc)

    _history(db, proposal.project_id, proposal.id, "cancelled", user.id, f"Deployment cancelled: {proposal.title}")
    _audit(db, user.id, proposal.project_id, proposal.id, "cancelled", {"title": proposal.title})
    await db.commit()
    await db.refresh(proposal)
    return proposal


async def list_proposals(db: AsyncSession, project_id: str, user: User, status_filter: str | None = None, limit: int = 50, offset: int = 0) -> list | None:
    project = await _get_project_for_user(db, project_id, user)
    if project is None:
        return None
    query = select(DeploymentExecutionProposal).where(DeploymentExecutionProposal.project_id == project_id)
    if status_filter:
        query = query.where(DeploymentExecutionProposal.status == status_filter)
    query = query.order_by(DeploymentExecutionProposal.created_at.desc()).limit(limit).offset(offset)
    result = await db.execute(query)
    return list(result.scalars().all())


async def get_proposal_detail(db: AsyncSession, proposal_id: str, user: User):
    return await _get_proposal_for_user(db, proposal_id, user)


async def get_deployment_history(db: AsyncSession, project_id: str, user: User) -> list | None:
    project = await _get_project_for_user(db, project_id, user)
    if project is None:
        return None
    result = await db.execute(
        select(DeploymentExecutionHistory).where(DeploymentExecutionHistory.project_id == project_id)
        .order_by(DeploymentExecutionHistory.created_at.desc())
    )
    return list(result.scalars().all())


async def _get_proposal_for_user(db: AsyncSession, proposal_id: str, user: User):
    result = await db.execute(
        select(DeploymentExecutionProposal)
        .join(Project, DeploymentExecutionProposal.project_id == Project.id)
        .where(DeploymentExecutionProposal.id == proposal_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()
