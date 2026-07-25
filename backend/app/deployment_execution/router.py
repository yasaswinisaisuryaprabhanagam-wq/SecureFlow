"""Deployment execution governance API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import User
from app.deployment_execution.schemas import (
    DeploymentHistoryItem, DeploymentPostureResponse, DeploymentProposalDetail,
    DeploymentProposalListItem, ProposeDeploymentRequest, RejectDeploymentRequest,
)
from app.deployment_execution.service import (
    approve_deployment, cancel_deployment, execute_deployment,
    get_deployment_history, get_deployment_posture, get_proposal_detail,
    list_proposals, propose_deployment, queue_deployment, reject_deployment,
)
from app.security.dependencies import get_current_user

router = APIRouter(tags=["deployment-execution"])


@router.get("/api/projects/{project_id}/deployment-execution", response_model=DeploymentPostureResponse)
async def get_posture(project_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    data = await get_deployment_posture(db, project_id, current_user)
    if data is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return data


@router.post("/api/projects/{project_id}/deployment-execution/propose", response_model=DeploymentProposalDetail, status_code=201)
async def propose(project_id: str, body: ProposeDeploymentRequest, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        p = await propose_deployment(db, project_id, current_user, body.title, body.target_environment, body.release_version, body.execution_mode, body.release_notes)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if p is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return DeploymentProposalDetail.model_validate(p)


@router.get("/api/projects/{project_id}/deployment-execution/proposals", response_model=list[DeploymentProposalListItem])
async def list_props(project_id: str, status_filter: str | None = Query(None, alias="status"), limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0), db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    props = await list_proposals(db, project_id, current_user, status_filter=status_filter, limit=limit, offset=offset)
    if props is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return [DeploymentProposalListItem.model_validate(p) for p in props]


@router.get("/api/deployment-execution/proposals/{proposal_id}", response_model=DeploymentProposalDetail)
async def get_detail(proposal_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    p = await get_proposal_detail(db, proposal_id, current_user)
    if p is None:
        raise HTTPException(status_code=404, detail="Proposal not found")
    return DeploymentProposalDetail.model_validate(p)


@router.post("/api/deployment-execution/proposals/{proposal_id}/approve", response_model=DeploymentProposalDetail)
async def approve(proposal_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        p = await approve_deployment(db, proposal_id, current_user)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if p is None:
        raise HTTPException(status_code=404, detail="Proposal not found")
    return DeploymentProposalDetail.model_validate(p)


@router.post("/api/deployment-execution/proposals/{proposal_id}/reject", response_model=DeploymentProposalDetail)
async def reject(proposal_id: str, body: RejectDeploymentRequest = RejectDeploymentRequest(), db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        p = await reject_deployment(db, proposal_id, body.reason, current_user)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if p is None:
        raise HTTPException(status_code=404, detail="Proposal not found")
    return DeploymentProposalDetail.model_validate(p)


@router.post("/api/deployment-execution/proposals/{proposal_id}/queue", response_model=DeploymentProposalDetail)
async def queue(proposal_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        p = await queue_deployment(db, proposal_id, current_user)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if p is None:
        raise HTTPException(status_code=404, detail="Proposal not found")
    return DeploymentProposalDetail.model_validate(p)


@router.post("/api/deployment-execution/proposals/{proposal_id}/execute", response_model=DeploymentProposalDetail)
async def execute(proposal_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        p = await execute_deployment(db, proposal_id, current_user)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if p is None:
        raise HTTPException(status_code=404, detail="Proposal not found")
    return DeploymentProposalDetail.model_validate(p)


@router.post("/api/deployment-execution/proposals/{proposal_id}/cancel", response_model=DeploymentProposalDetail)
async def cancel(proposal_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        p = await cancel_deployment(db, proposal_id, current_user)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if p is None:
        raise HTTPException(status_code=404, detail="Proposal not found")
    return DeploymentProposalDetail.model_validate(p)


@router.get("/api/projects/{project_id}/deployment-execution/history", response_model=list[DeploymentHistoryItem])
async def get_history(project_id: str, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    history = await get_deployment_history(db, project_id, current_user)
    if history is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return [DeploymentHistoryItem.model_validate(h) for h in history]
