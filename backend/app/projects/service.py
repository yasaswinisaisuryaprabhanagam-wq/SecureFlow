"""Project business logic and ownership helpers."""

import json

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AuditLog, Project, User
from app.projects.schemas import ProjectCreate, ProjectUpdate


async def get_project_for_user(
    db: AsyncSession, project_id: str, user: User
) -> Project | None:
    """Return project only if owned by user."""
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


async def list_user_projects(db: AsyncSession, user: User) -> list[Project]:
    """List all active projects owned by user."""
    result = await db.execute(
        select(Project)
        .where(Project.owner_id == user.id)
        .order_by(Project.created_at.desc())
    )
    return list(result.scalars().all())


async def create_project(db: AsyncSession, data: ProjectCreate, user: User) -> Project:
    """Create a new project owned by user."""
    project = Project(
        owner_id=user.id,
        name=data.name.strip(),
        description=data.description,
    )
    db.add(project)
    await db.flush()

    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=project.id,
        entity_type="project",
        entity_id=project.id,
        action="created",
        metadata_json=json.dumps({"name": project.name}),
    ))
    await db.commit()
    await db.refresh(project)
    return project


async def update_project(
    db: AsyncSession, project: Project, data: ProjectUpdate, user: User
) -> Project:
    """Update project fields."""
    changes: dict = {}
    if data.name is not None:
        changes["name"] = {"old": project.name, "new": data.name.strip()}
        project.name = data.name.strip()
    if data.description is not None:
        project.description = data.description
        changes["description"] = "updated"
    if data.status is not None:
        changes["status"] = {"old": project.status, "new": data.status.value}
        project.status = data.status.value

    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=project.id,
        entity_type="project",
        entity_id=project.id,
        action="updated",
        metadata_json=json.dumps({"changed_fields": list(changes.keys()), **changes}),
    ))
    await db.commit()
    await db.refresh(project)
    return project


async def delete_project(db: AsyncSession, project: Project, user: User) -> None:
    """Hard-delete a project."""
    project_id = project.id
    project_name = project.name

    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=project_id,
        entity_type="project",
        entity_id=project_id,
        action="deleted",
        metadata_json=json.dumps({"name": project_name}),
    ))
    await db.delete(project)
    await db.commit()
