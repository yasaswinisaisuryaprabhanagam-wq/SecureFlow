"""Release governance API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import User
from app.release_governance.schemas import (
    ProposeReleaseRequest, RejectReleaseRequest,
    ReleaseHistoryItem, ReleasePostureResponse,
    ReleaseProposalDetail, ReleaseProposalListItem,
)
from app.release_governance.service import (
    acknowledge_release, approve_release, get_proposal_detail,
    get_release_history, get_release_posture, list_proposals,
    propose_release, reject_release,
)
from app.security.dependencies import get_current_user

router = APIRouter(tags=["release-governance"])


@router.get("/api/projects/{project_id}/release-governance", response_model=ReleasePostureResponse)
async def get_posture(project_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    data = await get_release_posture(db, project_id, current_user)
    if data is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return data


@router.post("/api/projects/{project_id}/release-governance/propose", response_model=ReleaseProposalDetail, status_code=201)
async def propose(project_id: str, body: ProposeReleaseRequest, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        p = await propose_release(db, project_id, current_user, body.title, body.target_environment, body.release_version, body.release_notes)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if p is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return ReleaseProposalDetail.model_validate(p)


@router.get("/api/projects/{project_id}/release-governance/proposals", response_model=list[ReleaseProposalListItem])
async def list_props(project_id: str, status_filter: str | None = Query(None, alias="status"), limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0), db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    props = await list_proposals(db, project_id, current_user, status_filter=status_filter, limit=limit, offset=offset)
    if props is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return [ReleaseProposalListItem.model_validate(p) for p in props]


@router.get("/api/release-governance/proposals/{proposal_id}", response_model=ReleaseProposalDetail)
async def get_detail(proposal_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    p = await get_proposal_detail(db, proposal_id, current_user)
    if p is None:
        raise HTTPException(status_code=404, detail="Proposal not found")
    return ReleaseProposalDetail.model_validate(p)


@router.post("/api/release-governance/proposals/{proposal_id}/approve", response_model=ReleaseProposalDetail)
async def approve(proposal_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        p = await approve_release(db, proposal_id, current_user)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if p is None:
        raise HTTPException(status_code=404, detail="Proposal not found")
    return ReleaseProposalDetail.model_validate(p)


@router.post("/api/release-governance/proposals/{proposal_id}/reject", response_model=ReleaseProposalDetail)
async def reject(proposal_id: str, body: RejectReleaseRequest = RejectReleaseRequest(), db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        p = await reject_release(db, proposal_id, body.reason, current_user)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if p is None:
        raise HTTPException(status_code=404, detail="Proposal not found")
    return ReleaseProposalDetail.model_validate(p)


@router.post("/api/release-governance/proposals/{proposal_id}/acknowledge", response_model=ReleaseProposalDetail)
async def acknowledge(proposal_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        p = await acknowledge_release(db, proposal_id, current_user)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if p is None:
        raise HTTPException(status_code=404, detail="Proposal not found")
    return ReleaseProposalDetail.model_validate(p)


@router.get("/api/projects/{project_id}/release-governance/history", response_model=list[ReleaseHistoryItem])
async def get_history(project_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    history = await get_release_history(db, project_id, current_user)
    if history is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return [ReleaseHistoryItem.model_validate(h) for h in history]
