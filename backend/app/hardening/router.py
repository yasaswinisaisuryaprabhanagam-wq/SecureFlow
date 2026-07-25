"""Hardening API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import User
from app.hardening.schemas import GenerateHardeningRequest, HardeningPostureResponse, HardeningSnapshotDetail, HardeningSnapshotListItem
from app.hardening.service import archive_hardening_snapshot, export_hardening_report, generate_hardening_snapshot, get_hardening_posture, get_hardening_snapshot_detail, list_hardening_snapshots
from app.security.dependencies import get_current_user

router = APIRouter(tags=["hardening"])


@router.get("/api/projects/{project_id}/hardening", response_model=HardeningPostureResponse)
async def get_posture(project_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    data = await get_hardening_posture(db, project_id, current_user)
    if data is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return data


@router.post("/api/projects/{project_id}/hardening/generate", response_model=HardeningSnapshotDetail, status_code=201)
async def generate(project_id: str, body: GenerateHardeningRequest, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    snap = await generate_hardening_snapshot(db, project_id, body.title, current_user)
    if snap is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return HardeningSnapshotDetail.model_validate(snap)


@router.get("/api/projects/{project_id}/hardening/snapshots", response_model=list[HardeningSnapshotListItem])
async def list_snaps(project_id: str, limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0), db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    snaps = await list_hardening_snapshots(db, project_id, current_user, limit=limit, offset=offset)
    if snaps is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return [HardeningSnapshotListItem.model_validate(s) for s in snaps]


@router.get("/api/hardening/snapshots/{snapshot_id}", response_model=HardeningSnapshotDetail)
async def get_snap(snapshot_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    snap = await get_hardening_snapshot_detail(db, snapshot_id, current_user)
    if snap is None:
        raise HTTPException(status_code=404, detail="Snapshot not found")
    return HardeningSnapshotDetail.model_validate(snap)


@router.post("/api/hardening/snapshots/{snapshot_id}/archive", response_model=HardeningSnapshotDetail)
async def archive(snapshot_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        snap = await archive_hardening_snapshot(db, snapshot_id, current_user)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if snap is None:
        raise HTTPException(status_code=404, detail="Snapshot not found")
    return HardeningSnapshotDetail.model_validate(snap)


@router.get("/api/projects/{project_id}/hardening/report")
async def export_report(project_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    data = await export_hardening_report(db, project_id, current_user)
    if data is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return data
