"""Operations dashboard service layer."""

import json
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AuditLog, OperationsDashboardSnapshot, Project, User
from app.orchestration.chain import build_project_artifact_chain
from app.operations_dashboard.compliance import build_compliance_summary
from app.operations_dashboard.health import build_operations_health
from app.operations_dashboard.metrics import build_operations_metrics


async def _get_project_for_user(db: AsyncSession, project_id: str, user: User):
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


def _audit(db, user_id, project_id, entity_id, action, metadata):
    safe = {k: v for k, v in metadata.items() if k not in ("api_key", "secret", "password", "token")}
    db.add(AuditLog(
        actor_user_id=user_id, project_id=project_id,
        entity_type="operations_dashboard", entity_id=entity_id,
        action=action, metadata_json=json.dumps(safe, default=str),
    ))


async def get_dashboard(db: AsyncSession, project_id: str, user: User) -> dict | None:
    project = await _get_project_for_user(db, project_id, user)
    if project is None:
        return None

    chain = await build_project_artifact_chain(project_id, user, db)
    metrics = build_operations_metrics(chain)
    compliance = build_compliance_summary(chain)
    health = build_operations_health(chain)

    blocked = []
    if chain:
        for stage_name in ["planning", "design", "security_review", "development_plan", "code_review", "test_plan", "security_test_plan", "deployment_readiness"]:
            info = getattr(chain, stage_name)
            if info.status in ("missing", "rejected", "failed"):
                blocked.append({"category": "artifact", "title": stage_name, "reason": f"{stage_name} is {info.status}.", "source_type": "artifact", "source_id": info.id})

    summary = f"Health: {health['status']}. Completion: {metrics['artifact_completion_percent']}%. Compliance: {compliance['overall_status']}."

    return {
        "project_id": project_id,
        "health": health,
        "metrics": metrics,
        "compliance": compliance,
        "blocked_items": blocked,
        "safe_summary": summary,
    }


async def generate_snapshot(db: AsyncSession, project_id: str, title: str, user: User) -> OperationsDashboardSnapshot | None:
    project = await _get_project_for_user(db, project_id, user)
    if project is None:
        return None

    chain = await build_project_artifact_chain(project_id, user, db)
    metrics = build_operations_metrics(chain)
    compliance = build_compliance_summary(chain)
    health = build_operations_health(chain)

    snapshot = OperationsDashboardSnapshot(
        project_id=project_id, owner_id=user.id, title=title,
        status="generated", report_version="v1",
        summary_json=json.dumps(f"Health: {health['status']}. Completion: {metrics['artifact_completion_percent']}%."),
        metrics_json=json.dumps(metrics),
        compliance_json=json.dumps(compliance),
        health_json=json.dumps(health),
        blocked_items_json=None,
    )
    db.add(snapshot)
    await db.flush()

    _audit(db, user.id, project_id, snapshot.id, "created", {
        "title": title, "health_status": health["status"],
        "artifact_completion_percent": metrics["artifact_completion_percent"],
        "overall_compliance_status": compliance["overall_status"],
    })

    await db.commit()
    await db.refresh(snapshot)
    return snapshot


async def list_snapshots(db: AsyncSession, project_id: str, user: User, limit: int = 50, offset: int = 0) -> list | None:
    project = await _get_project_for_user(db, project_id, user)
    if project is None:
        return None
    result = await db.execute(
        select(OperationsDashboardSnapshot).where(OperationsDashboardSnapshot.project_id == project_id)
        .order_by(OperationsDashboardSnapshot.created_at.desc()).limit(limit).offset(offset)
    )
    return list(result.scalars().all())


async def get_snapshot_detail(db: AsyncSession, snapshot_id: str, user: User):
    result = await db.execute(
        select(OperationsDashboardSnapshot)
        .join(Project, OperationsDashboardSnapshot.project_id == Project.id)
        .where(OperationsDashboardSnapshot.id == snapshot_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


async def archive_snapshot(db: AsyncSession, snapshot_id: str, user: User):
    snapshot = await get_snapshot_detail(db, snapshot_id, user)
    if snapshot is None:
        return None
    if snapshot.status != "generated":
        raise ValueError(f"Cannot archive snapshot with status '{snapshot.status}'.")
    snapshot.status = "archived"
    snapshot.archived_at = datetime.now(timezone.utc)
    _audit(db, user.id, snapshot.project_id, snapshot.id, "archived", {"title": snapshot.title})
    await db.commit()
    await db.refresh(snapshot)
    return snapshot


async def export_dashboard(db: AsyncSession, project_id: str, user: User) -> dict | None:
    """Export safe dashboard data as JSON."""
    data = await get_dashboard(db, project_id, user)
    if data is None:
        return None
    _audit(db, user.id, project_id, project_id, "exported", {"project_id": project_id})
    await db.commit()
    return data
