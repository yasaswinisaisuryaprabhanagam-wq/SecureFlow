"""Release governance service layer."""

import json
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AuditLog, Project, ReleaseDecisionHistory, ReleaseProposal, User
from app.orchestration.chain import build_project_artifact_chain
from app.release_governance.eligibility import build_release_eligibility


async def _get_project_for_user(db: AsyncSession, project_id: str, user: User):
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


def _audit(db, user_id, project_id, entity_id, action, metadata):
    safe = {k: v for k, v in metadata.items()
            if k not in ("api_key", "secret", "password", "token", "diff_text")}
    db.add(AuditLog(
        actor_user_id=user_id, project_id=project_id,
        entity_type="release_governance", entity_id=entity_id,
        action=action, metadata_json=json.dumps(safe, default=str),
    ))


def _history(db, project_id, proposal_id, event_type, actor_id, message, details=None):
    db.add(ReleaseDecisionHistory(
        project_id=project_id, release_proposal_id=proposal_id,
        event_type=event_type, actor_user_id=actor_id,
        message=message[:500],
        safe_details_json=json.dumps(details, default=str) if details else None,
    ))


async def get_release_posture(db: AsyncSession, project_id: str, user: User) -> dict | None:
    project = await _get_project_for_user(db, project_id, user)
    if project is None:
        return None

    chain = await build_project_artifact_chain(project_id, user, db)
    elig = build_release_eligibility(chain)

    # Count proposals
    result = await db.execute(
        select(ReleaseProposal.status).where(ReleaseProposal.project_id == project_id)
    )
    statuses = [r[0] for r in result.all()]
    total = len(statuses)
    approved = statuses.count("approved") + statuses.count("acknowledged")
    rejected = statuses.count("rejected")

    summary = f"Release eligibility: {elig.status}. {total} proposal(s), {approved} approved, {rejected} rejected."

    return {
        "project_id": project_id,
        "eligibility_status": elig.status,
        "blockers": elig.blockers,
        "warnings": elig.warnings,
        "safe_context": elig.safe_context,
        "total_proposals": total,
        "approved_count": approved,
        "rejected_count": rejected,
        "safe_summary": summary,
    }


async def propose_release(
    db: AsyncSession, project_id: str, user: User,
    title: str, target_environment: str, release_version: str, release_notes: str | None,
) -> ReleaseProposal | None:
    project = await _get_project_for_user(db, project_id, user)
    if project is None:
        return None

    chain = await build_project_artifact_chain(project_id, user, db)
    elig = build_release_eligibility(chain)

    status = "ready_for_approval" if elig.status == "eligible" else "proposed"

    proposal = ReleaseProposal(
        project_id=project_id, owner_id=user.id, title=title,
        status=status, release_version=release_version,
        target_environment=target_environment,
        eligibility_status=elig.status,
        eligibility_reasons_json=json.dumps(elig.reasons),
        blockers_json=json.dumps(elig.blockers) if elig.blockers else None,
        warnings_json=json.dumps(elig.warnings) if elig.warnings else None,
        safe_context_json=json.dumps(elig.safe_context),
        release_notes=release_notes,
    )
    db.add(proposal)
    await db.flush()

    _history(db, project_id, proposal.id, "proposed", user.id,
             f"Release proposal created: {title}")
    _audit(db, user.id, project_id, proposal.id, "created", {
        "title": title, "release_version": release_version,
        "target_environment": target_environment,
        "eligibility_status": elig.status, "status": status,
    })

    await db.commit()
    await db.refresh(proposal)
    return proposal


async def approve_release(db: AsyncSession, proposal_id: str, user: User) -> ReleaseProposal | None:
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

    _history(db, proposal.project_id, proposal.id, "approved", user.id,
             f"Release approved: {proposal.title}")
    _audit(db, user.id, proposal.project_id, proposal.id, "approved", {
        "title": proposal.title, "release_version": proposal.release_version,
        "target_environment": proposal.target_environment,
    })

    await db.commit()
    await db.refresh(proposal)
    return proposal


async def reject_release(
    db: AsyncSession, proposal_id: str, reason: str | None, user: User,
) -> ReleaseProposal | None:
    proposal = await _get_proposal_for_user(db, proposal_id, user)
    if proposal is None:
        return None

    if proposal.status in ("approved", "acknowledged", "rejected"):
        raise ValueError(f"Cannot reject proposal with status '{proposal.status}'.")

    proposal.status = "rejected"
    proposal.rejected_at = datetime.now(timezone.utc)
    proposal.rejected_by_user_id = user.id
    proposal.rejection_reason = (reason or "")[:2000]

    _history(db, proposal.project_id, proposal.id, "rejected", user.id,
             f"Release rejected: {(reason or 'no reason')[:200]}")
    _audit(db, user.id, proposal.project_id, proposal.id, "rejected", {
        "title": proposal.title, "reason": (reason or "")[:500],
    })

    await db.commit()
    await db.refresh(proposal)
    return proposal


async def acknowledge_release(db: AsyncSession, proposal_id: str, user: User) -> ReleaseProposal | None:
    proposal = await _get_proposal_for_user(db, proposal_id, user)
    if proposal is None:
        return None

    if proposal.status != "approved":
        raise ValueError(f"Cannot acknowledge proposal with status '{proposal.status}'. Must be approved first.")

    proposal.status = "acknowledged"
    proposal.acknowledged_at = datetime.now(timezone.utc)

    _history(db, proposal.project_id, proposal.id, "acknowledged", user.id,
             f"Release acknowledged: {proposal.title}")
    _audit(db, user.id, proposal.project_id, proposal.id, "acknowledged", {
        "title": proposal.title,
    })

    await db.commit()
    await db.refresh(proposal)
    return proposal


async def list_proposals(
    db: AsyncSession, project_id: str, user: User,
    status_filter: str | None = None, limit: int = 50, offset: int = 0,
) -> list[ReleaseProposal] | None:
    project = await _get_project_for_user(db, project_id, user)
    if project is None:
        return None

    query = select(ReleaseProposal).where(ReleaseProposal.project_id == project_id)
    if status_filter:
        query = query.where(ReleaseProposal.status == status_filter)
    query = query.order_by(ReleaseProposal.created_at.desc()).limit(limit).offset(offset)
    result = await db.execute(query)
    return list(result.scalars().all())


async def get_proposal_detail(db: AsyncSession, proposal_id: str, user: User) -> ReleaseProposal | None:
    return await _get_proposal_for_user(db, proposal_id, user)


async def get_release_history(
    db: AsyncSession, project_id: str, user: User,
) -> list[ReleaseDecisionHistory] | None:
    project = await _get_project_for_user(db, project_id, user)
    if project is None:
        return None

    result = await db.execute(
        select(ReleaseDecisionHistory)
        .where(ReleaseDecisionHistory.project_id == project_id)
        .order_by(ReleaseDecisionHistory.created_at.desc())
    )
    return list(result.scalars().all())


async def _get_proposal_for_user(db: AsyncSession, proposal_id: str, user: User):
    result = await db.execute(
        select(ReleaseProposal)
        .join(Project, ReleaseProposal.project_id == Project.id)
        .where(ReleaseProposal.id == proposal_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()
