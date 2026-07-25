"""Audit log API endpoint."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.audit.schemas import AuditLogResponse
from app.database import get_db
from app.models import AuditLog, Project, User
from app.security.dependencies import get_current_user

router = APIRouter(tags=["audit"])


@router.get(
    "/api/projects/{project_id}/audit",
    response_model=list[AuditLogResponse],
)
async def get_audit_log(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[AuditLogResponse]:
    """Return audit log for a project owned by the current user."""
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == current_user.id)
    )
    if result.scalar_one_or_none() is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    logs = await db.execute(
        select(AuditLog)
        .where(AuditLog.project_id == project_id)
        .order_by(AuditLog.created_at.desc())
    )
    return [AuditLogResponse.model_validate(log) for log in logs.scalars().all()]
