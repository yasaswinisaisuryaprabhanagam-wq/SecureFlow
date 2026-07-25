"""Work item, acceptance criteria, and security requirement API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import User
from app.security.dependencies import get_current_user
from app.work_items.schemas import (
    AcceptanceCriterionCreate,
    AcceptanceCriterionResponse,
    AcceptanceCriterionUpdate,
    SecurityRequirementCreate,
    SecurityRequirementResponse,
    SecurityRequirementUpdate,
    WorkItemCreate,
    WorkItemResponse,
    WorkItemUpdate,
)
from app.work_items.service import (
    create_criterion,
    create_security_req,
    create_work_item,
    delete_criterion,
    delete_security_req,
    delete_work_item,
    get_criterion_for_user,
    get_security_req_for_user,
    get_work_item_for_user,
    list_criteria,
    list_security_reqs,
    list_work_items,
    update_criterion,
    update_security_req,
    update_work_item,
)

router = APIRouter(tags=["work-items"])


# ── Work Items ──


@router.post(
    "/api/projects/{project_id}/work-items",
    response_model=WorkItemResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_item(
    project_id: str,
    data: WorkItemCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> WorkItemResponse:
    try:
        item = await create_work_item(db, project_id, data, current_user)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return WorkItemResponse.model_validate(item)


@router.get(
    "/api/projects/{project_id}/work-items",
    response_model=list[WorkItemResponse],
)
async def list_items(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[WorkItemResponse]:
    items = await list_work_items(db, project_id, current_user)
    if items is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return [WorkItemResponse.model_validate(i) for i in items]


@router.get("/api/work-items/{work_item_id}", response_model=WorkItemResponse)
async def get_item(
    work_item_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> WorkItemResponse:
    item = await get_work_item_for_user(db, work_item_id, current_user)
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Work item not found")
    return WorkItemResponse.model_validate(item)


@router.patch("/api/work-items/{work_item_id}", response_model=WorkItemResponse)
async def patch_item(
    work_item_id: str,
    data: WorkItemUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> WorkItemResponse:
    item = await get_work_item_for_user(db, work_item_id, current_user)
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Work item not found")
    try:
        item = await update_work_item(db, item, data, current_user)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    return WorkItemResponse.model_validate(item)


@router.delete("/api/work-items/{work_item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_item(
    work_item_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    item = await get_work_item_for_user(db, work_item_id, current_user)
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Work item not found")
    await delete_work_item(db, item, current_user)


# ── Acceptance Criteria ──


@router.post(
    "/api/work-items/{work_item_id}/acceptance-criteria",
    response_model=AcceptanceCriterionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_criterion(
    work_item_id: str,
    data: AcceptanceCriterionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AcceptanceCriterionResponse:
    ac = await create_criterion(db, work_item_id, data, current_user)
    if ac is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Work item not found")
    return AcceptanceCriterionResponse.model_validate(ac)


@router.get(
    "/api/work-items/{work_item_id}/acceptance-criteria",
    response_model=list[AcceptanceCriterionResponse],
)
async def get_criteria(
    work_item_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[AcceptanceCriterionResponse]:
    criteria = await list_criteria(db, work_item_id, current_user)
    if criteria is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Work item not found")
    return [AcceptanceCriterionResponse.model_validate(c) for c in criteria]


@router.patch(
    "/api/acceptance-criteria/{criterion_id}",
    response_model=AcceptanceCriterionResponse,
)
async def patch_criterion(
    criterion_id: str,
    data: AcceptanceCriterionUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AcceptanceCriterionResponse:
    ac = await get_criterion_for_user(db, criterion_id, current_user)
    if ac is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Acceptance criterion not found"
        )
    ac = await update_criterion(db, ac, data, current_user)
    return AcceptanceCriterionResponse.model_validate(ac)


@router.delete(
    "/api/acceptance-criteria/{criterion_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def remove_criterion(
    criterion_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    ac = await get_criterion_for_user(db, criterion_id, current_user)
    if ac is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Acceptance criterion not found"
        )
    await delete_criterion(db, ac, current_user)


# ── Security Requirements ──


@router.post(
    "/api/work-items/{work_item_id}/security-requirements",
    response_model=SecurityRequirementResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_security_req(
    work_item_id: str,
    data: SecurityRequirementCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SecurityRequirementResponse:
    sr = await create_security_req(db, work_item_id, data, current_user)
    if sr is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Work item not found")
    return SecurityRequirementResponse.model_validate(sr)


@router.get(
    "/api/work-items/{work_item_id}/security-requirements",
    response_model=list[SecurityRequirementResponse],
)
async def get_security_reqs(
    work_item_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[SecurityRequirementResponse]:
    reqs = await list_security_reqs(db, work_item_id, current_user)
    if reqs is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Work item not found")
    return [SecurityRequirementResponse.model_validate(r) for r in reqs]


@router.patch(
    "/api/security-requirements/{security_requirement_id}",
    response_model=SecurityRequirementResponse,
)
async def patch_security_req(
    security_requirement_id: str,
    data: SecurityRequirementUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SecurityRequirementResponse:
    sr = await get_security_req_for_user(db, security_requirement_id, current_user)
    if sr is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Security requirement not found"
        )
    sr = await update_security_req(db, sr, data, current_user)
    return SecurityRequirementResponse.model_validate(sr)


@router.delete(
    "/api/security-requirements/{security_requirement_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def remove_security_req(
    security_requirement_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> None:
    sr = await get_security_req_for_user(db, security_requirement_id, current_user)
    if sr is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Security requirement not found"
        )
    await delete_security_req(db, sr, current_user)
