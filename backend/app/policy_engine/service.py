"""Policy engine service layer."""

import json
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import AuditLog, PolicyDecision, Project, User
from app.policy_engine.context import PolicyContext, build_policy_context
from app.policy_engine.rules import evaluate_policy, PolicyDecisionResult
from app.policy_engine.summaries import build_policy_summary


async def _get_project_for_user(db: AsyncSession, project_id: str, user: User):
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


def _to_blockers_list(blockers) -> list[dict]:
    return [{"code": b.code, "message": b.message, "category": b.category} for b in blockers]


def _to_warnings_list(warnings) -> list[dict]:
    return [{"code": w.code, "message": w.message, "category": w.category} for w in warnings]


async def get_project_policy_posture(
    db: AsyncSession, project_id: str, user: User,
) -> dict | None:
    """Get current policy posture for a project."""
    project = await _get_project_for_user(db, project_id, user)
    if project is None:
        return None

    # Count recent decisions by querying all and counting in Python
    all_result = await db.execute(
        select(PolicyDecision.effect).where(PolicyDecision.project_id == project_id)
    )
    effects = [r[0] for r in all_result.all()]
    total = len(effects)
    denials = effects.count("deny")
    allows = effects.count("allow")
    reviews = effects.count("needs_human_review")

    summary = f"{total} policy decision(s): {allows} allowed, {denials} denied, {reviews} need review."

    return {
        "project_id": project_id,
        "owner_id": user.id,
        "policy_version": getattr(settings, "policy_engine_version", "v1"),
        "total_decisions": total,
        "recent_denials": denials,
        "recent_allows": allows,
        "recent_reviews": reviews,
        "safe_summary": summary,
    }


async def evaluate_project_policy(
    db: AsyncSession, project_id: str, user: User,
    action_name: str, resource_type: str, resource_id: str | None,
    payload: dict | None,
) -> dict | None:
    """Evaluate policy for an action and persist the decision."""
    project = await _get_project_for_user(db, project_id, user)
    if project is None:
        return None

    ctx = build_policy_context(
        project_id=project_id,
        project_owned=True,
        actor_user_id=user.id,
        owner_id=project.owner_id,
        action_name=action_name,
        resource_type=resource_type,
        resource_id=resource_id,
        payload=payload,
    )

    decision = evaluate_policy(ctx)

    blockers_list = _to_blockers_list(decision.blockers)
    warnings_list = _to_warnings_list(decision.warnings)
    safe_ctx = ctx.to_safe_dict()
    summary = build_policy_summary(decision.effect, decision.decision_code, decision.reason_summary)

    # Persist decision
    pd = PolicyDecision(
        project_id=project_id,
        owner_id=project.owner_id,
        actor_user_id=user.id,
        resource_type=resource_type,
        resource_id=resource_id,
        action_name=action_name,
        effect=decision.effect,
        decision_code=decision.decision_code,
        reason_summary=decision.reason_summary[:500],
        blockers_json=json.dumps(blockers_list) if blockers_list else None,
        warnings_json=json.dumps(warnings_list) if warnings_list else None,
        safe_context_json=json.dumps(safe_ctx),
        policy_version=getattr(settings, "policy_engine_version", "v1"),
        created_by_user_id=user.id,
    )
    db.add(pd)
    await db.flush()

    # Audit log
    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=project_id,
        entity_type="policy_decision",
        entity_id=pd.id,
        action=decision.effect,
        metadata_json=json.dumps({
            "action_name": action_name,
            "resource_type": resource_type,
            "effect": decision.effect,
            "decision_code": decision.decision_code,
            "policy_version": pd.policy_version,
        }),
    ))

    await db.commit()
    await db.refresh(pd)

    return {
        "summary": summary,
        "project_id": project_id,
        "action_name": action_name,
        "resource_type": resource_type,
        "resource_id": resource_id,
        "effect": decision.effect,
        "decision_code": decision.decision_code,
        "reason_summary": decision.reason_summary,
        "blockers": blockers_list,
        "warnings": warnings_list,
        "safe_context": safe_ctx,
        "recommendations": decision.recommendations,
        "policy_version": pd.policy_version,
    }


async def list_policy_decisions(
    db: AsyncSession, project_id: str, user: User,
    action_name: str | None = None,
    resource_type: str | None = None,
    effect: str | None = None,
    decision_code: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[PolicyDecision] | None:
    project = await _get_project_for_user(db, project_id, user)
    if project is None:
        return None

    query = select(PolicyDecision).where(PolicyDecision.project_id == project_id)
    if action_name:
        query = query.where(PolicyDecision.action_name == action_name)
    if resource_type:
        query = query.where(PolicyDecision.resource_type == resource_type)
    if effect:
        query = query.where(PolicyDecision.effect == effect)
    if decision_code:
        query = query.where(PolicyDecision.decision_code == decision_code)

    query = query.order_by(PolicyDecision.created_at.desc()).limit(limit).offset(offset)
    result = await db.execute(query)
    return list(result.scalars().all())


async def get_policy_decision_detail(
    db: AsyncSession, decision_id: str, user: User,
) -> PolicyDecision | None:
    result = await db.execute(
        select(PolicyDecision)
        .join(Project, PolicyDecision.project_id == Project.id)
        .where(PolicyDecision.id == decision_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()
