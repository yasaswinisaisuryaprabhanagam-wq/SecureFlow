"""Work item, acceptance criteria, and security requirement business logic."""

import json

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    AcceptanceCriterion,
    AuditLog,
    Project,
    SecurityRequirement,
    User,
    WorkItem,
)
from app.work_items.schemas import (
    AcceptanceCriterionCreate,
    AcceptanceCriterionUpdate,
    SecurityRequirementCreate,
    SecurityRequirementUpdate,
    WorkItemCreate,
    WorkItemUpdate,
)


# ── Ownership helpers ──


async def _get_project_for_user(
    db: AsyncSession, project_id: str, user: User
) -> Project | None:
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


async def get_work_item_for_user(
    db: AsyncSession, work_item_id: str, user: User
) -> WorkItem | None:
    """Return work item only if its project is owned by user."""
    result = await db.execute(
        select(WorkItem)
        .join(Project, WorkItem.project_id == Project.id)
        .where(WorkItem.id == work_item_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


async def get_criterion_for_user(
    db: AsyncSession, criterion_id: str, user: User
) -> AcceptanceCriterion | None:
    result = await db.execute(
        select(AcceptanceCriterion)
        .join(WorkItem, AcceptanceCriterion.work_item_id == WorkItem.id)
        .join(Project, WorkItem.project_id == Project.id)
        .where(AcceptanceCriterion.id == criterion_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


async def get_security_req_for_user(
    db: AsyncSession, req_id: str, user: User
) -> SecurityRequirement | None:
    result = await db.execute(
        select(SecurityRequirement)
        .join(WorkItem, SecurityRequirement.work_item_id == WorkItem.id)
        .join(Project, WorkItem.project_id == Project.id)
        .where(SecurityRequirement.id == req_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


# ── Work Items ──


async def create_work_item(
    db: AsyncSession, project_id: str, data: WorkItemCreate, user: User
) -> WorkItem | None:
    project = await _get_project_for_user(db, project_id, user)
    if project is None:
        return None

    if data.parent_id is not None:
        parent_result = await db.execute(
            select(WorkItem).where(
                WorkItem.id == data.parent_id, WorkItem.project_id == project_id
            )
        )
        if parent_result.scalar_one_or_none() is None:
            raise ValueError("parent_id must belong to the same project")

    item = WorkItem(
        project_id=project_id,
        created_by_id=user.id,
        item_type=data.item_type.value,
        title=data.title.strip(),
        description=data.description,
        status=data.status.value,
        priority=data.priority.value,
        parent_id=data.parent_id,
    )
    db.add(item)
    await db.flush()

    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=project_id,
        entity_type="work_item",
        entity_id=item.id,
        action="created",
        metadata_json=json.dumps({
            "item_type": item.item_type, "title": item.title
        }),
    ))
    await db.commit()
    await db.refresh(item)
    return item


async def list_work_items(
    db: AsyncSession, project_id: str, user: User
) -> list[WorkItem] | None:
    project = await _get_project_for_user(db, project_id, user)
    if project is None:
        return None
    result = await db.execute(
        select(WorkItem)
        .where(WorkItem.project_id == project_id)
        .order_by(WorkItem.created_at.desc())
    )
    return list(result.scalars().all())


async def update_work_item(
    db: AsyncSession, item: WorkItem, data: WorkItemUpdate, user: User
) -> WorkItem:
    changes: dict = {}
    if data.title is not None:
        changes["title"] = {"old": item.title, "new": data.title.strip()}
        item.title = data.title.strip()
    if data.description is not None:
        item.description = data.description
        changes["description"] = "updated"
    if data.status is not None:
        changes["old_status"] = item.status
        changes["new_status"] = data.status.value
        item.status = data.status.value
    if data.priority is not None:
        changes["old_priority"] = item.priority
        changes["new_priority"] = data.priority.value
        item.priority = data.priority.value
    if data.parent_id is not None:
        parent_result = await db.execute(
            select(WorkItem).where(
                WorkItem.id == data.parent_id, WorkItem.project_id == item.project_id
            )
        )
        if parent_result.scalar_one_or_none() is None:
            raise ValueError("parent_id must belong to the same project")
        item.parent_id = data.parent_id

    action = "status_changed" if "new_status" in changes else "updated"
    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=item.project_id,
        entity_type="work_item",
        entity_id=item.id,
        action=action,
        metadata_json=json.dumps({"changed_fields": list(changes.keys()), **changes}),
    ))
    await db.commit()
    await db.refresh(item)
    return item


async def delete_work_item(db: AsyncSession, item: WorkItem, user: User) -> None:
    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=item.project_id,
        entity_type="work_item",
        entity_id=item.id,
        action="deleted",
        metadata_json=json.dumps({"title": item.title, "item_type": item.item_type}),
    ))
    await db.delete(item)
    await db.commit()


# ── Acceptance Criteria ──


async def create_criterion(
    db: AsyncSession, work_item_id: str, data: AcceptanceCriterionCreate, user: User
) -> AcceptanceCriterion | None:
    item = await get_work_item_for_user(db, work_item_id, user)
    if item is None:
        return None
    ac = AcceptanceCriterion(
        work_item_id=work_item_id,
        text=data.text.strip(),
    )
    db.add(ac)
    await db.flush()

    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=item.project_id,
        entity_type="acceptance_criterion",
        entity_id=ac.id,
        action="created",
        metadata_json=json.dumps({"text": ac.text[:100]}),
    ))
    await db.commit()
    await db.refresh(ac)
    return ac


async def list_criteria(
    db: AsyncSession, work_item_id: str, user: User
) -> list[AcceptanceCriterion] | None:
    item = await get_work_item_for_user(db, work_item_id, user)
    if item is None:
        return None
    result = await db.execute(
        select(AcceptanceCriterion)
        .where(AcceptanceCriterion.work_item_id == work_item_id)
        .order_by(AcceptanceCriterion.created_at)
    )
    return list(result.scalars().all())


async def update_criterion(
    db: AsyncSession, ac: AcceptanceCriterion, data: AcceptanceCriterionUpdate, user: User
) -> AcceptanceCriterion:
    item = await get_work_item_for_user(db, ac.work_item_id, user)
    if item is None:
        raise ValueError("Work item not found")
    changes: dict = {}
    if data.text is not None:
        changes["text"] = "updated"
        ac.text = data.text.strip()
    if data.is_completed is not None:
        changes["is_completed"] = data.is_completed
        ac.is_completed = data.is_completed

    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=item.project_id,
        entity_type="acceptance_criterion",
        entity_id=ac.id,
        action="updated",
        metadata_json=json.dumps(changes),
    ))
    await db.commit()
    await db.refresh(ac)
    return ac


async def delete_criterion(
    db: AsyncSession, ac: AcceptanceCriterion, user: User
) -> None:
    item = await get_work_item_for_user(db, ac.work_item_id, user)
    if item is None:
        raise ValueError("Work item not found")
    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=item.project_id,
        entity_type="acceptance_criterion",
        entity_id=ac.id,
        action="deleted",
        metadata_json=json.dumps({"text": ac.text[:100]}),
    ))
    await db.delete(ac)
    await db.commit()


# ── Security Requirements ──


async def create_security_req(
    db: AsyncSession, work_item_id: str, data: SecurityRequirementCreate, user: User
) -> SecurityRequirement | None:
    item = await get_work_item_for_user(db, work_item_id, user)
    if item is None:
        return None
    sr = SecurityRequirement(
        work_item_id=work_item_id,
        category=data.category.value,
        requirement=data.requirement.strip(),
        status=data.status.value,
    )
    db.add(sr)
    await db.flush()

    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=item.project_id,
        entity_type="security_requirement",
        entity_id=sr.id,
        action="created",
        metadata_json=json.dumps({"category": sr.category, "requirement": sr.requirement[:100]}),
    ))
    await db.commit()
    await db.refresh(sr)
    return sr


async def list_security_reqs(
    db: AsyncSession, work_item_id: str, user: User
) -> list[SecurityRequirement] | None:
    item = await get_work_item_for_user(db, work_item_id, user)
    if item is None:
        return None
    result = await db.execute(
        select(SecurityRequirement)
        .where(SecurityRequirement.work_item_id == work_item_id)
        .order_by(SecurityRequirement.created_at)
    )
    return list(result.scalars().all())


async def update_security_req(
    db: AsyncSession, sr: SecurityRequirement, data: SecurityRequirementUpdate, user: User
) -> SecurityRequirement:
    item = await get_work_item_for_user(db, sr.work_item_id, user)
    if item is None:
        raise ValueError("Work item not found")
    changes: dict = {}
    if data.category is not None:
        changes["category"] = {"old": sr.category, "new": data.category.value}
        sr.category = data.category.value
    if data.requirement is not None:
        changes["requirement"] = "updated"
        sr.requirement = data.requirement.strip()
    if data.status is not None:
        changes["status"] = {"old": sr.status, "new": data.status.value}
        sr.status = data.status.value

    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=item.project_id,
        entity_type="security_requirement",
        entity_id=sr.id,
        action="updated",
        metadata_json=json.dumps(changes),
    ))
    await db.commit()
    await db.refresh(sr)
    return sr


async def delete_security_req(
    db: AsyncSession, sr: SecurityRequirement, user: User
) -> None:
    item = await get_work_item_for_user(db, sr.work_item_id, user)
    if item is None:
        raise ValueError("Work item not found")
    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=item.project_id,
        entity_type="security_requirement",
        entity_id=sr.id,
        action="deleted",
        metadata_json=json.dumps({"category": sr.category}),
    ))
    await db.delete(sr)
    await db.commit()
