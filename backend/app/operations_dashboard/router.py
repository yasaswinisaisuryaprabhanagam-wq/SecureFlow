"""Operations dashboard API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import User
from app.operations_dashboard.schemas import (
    DashboardResponse, GenerateSnapshotRequest, SnapshotDetail, SnapshotListItem,
)
from app.operations_dashboard.service import (
    archive_snapshot, export_dashboard, generate_snapshot,
    get_dashboard, get_snapshot_detail, list_snapshots,
)
from app.security.dependencies import get_current_user

router = APIRouter(tags=["operations-dashboard"])


@router.get("/api/projects/{project_id}/operations-dashboard", response_model=DashboardResponse)
async def get_ops_dashboard(project_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    data = await get_dashboard(db, project_id, current_user)
    if data is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return data


@router.post("/api/projects/{project_id}/operations-dashboard/generate", response_model=SnapshotDetail, status_code=201)
async def generate(project_id: str, body: GenerateSnapshotRequest, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    snap = await generate_snapshot(db, project_id, body.title, current_user)
    if snap is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return SnapshotDetail.model_validate(snap)


@router.get("/api/projects/{project_id}/operations-dashboard/snapshots", response_model=list[SnapshotListItem])
async def list_snaps(project_id: str, limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0), db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    snaps = await list_snapshots(db, project_id, current_user, limit=limit, offset=offset)
    if snaps is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return [SnapshotListItem.model_validate(s) for s in snaps]


@router.get("/api/operations-dashboard/snapshots/{snapshot_id}", response_model=SnapshotDetail)
async def get_snap(snapshot_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    snap = await get_snapshot_detail(db, snapshot_id, current_user)
    if snap is None:
        raise HTTPException(status_code=404, detail="Snapshot not found")
    return SnapshotDetail.model_validate(snap)


@router.post("/api/operations-dashboard/snapshots/{snapshot_id}/archive", response_model=SnapshotDetail)
async def archive(snapshot_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        snap = await archive_snapshot(db, snapshot_id, current_user)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if snap is None:
        raise HTTPException(status_code=404, detail="Snapshot not found")
    return SnapshotDetail.model_validate(snap)


@router.get("/api/projects/{project_id}/operations-dashboard/export")
async def export_ops(project_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    data = await export_dashboard(db, project_id, current_user)
    if data is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return data
