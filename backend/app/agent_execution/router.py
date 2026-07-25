"""Agent execution request API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent_execution.schemas import (
    ExecuteRequest,
    ExecutionRequestDetail,
    ExecutionRequestListItem,
    NextExecutableAction,
    ProposeExecutionRequest,
    RejectRequest,
    UpdateInputsRequest,
)
from app.agent_execution.service import (
    approve_request,
    cancel_request,
    execute_request,
    get_next_executable_action,
    get_request_detail,
    list_requests,
    propose_execution_request,
    reject_request,
    update_request_inputs,
)
from app.database import get_db
from app.models import User
from app.security.dependencies import get_current_user

router = APIRouter(tags=["agent-execution"])


@router.get(
    "/api/projects/{project_id}/agent-execution/next",
    response_model=NextExecutableAction,
)
async def get_next_action(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get next executable action for a project. No LLM call, no side effects."""
    proposal = await get_next_executable_action(db, project_id, current_user)
    if proposal is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return NextExecutableAction(
        is_executable=proposal.is_executable,
        action_type=proposal.action_type,
        specialist_agent=proposal.specialist_agent,
        target_stage=proposal.target_stage,
        label=proposal.label,
        description=proposal.description,
        required_inputs=[d for d in proposal.required_inputs] if proposal.required_inputs else None,
        prerequisites=proposal.prerequisites or None,
        security_notes=proposal.security_notes or None,
        navigation_guidance=proposal.navigation_guidance,
        current_stage=proposal.current_stage,
        lifecycle_status=proposal.lifecycle_status,
        gate_result=proposal.gate_result,
        completion_percent=proposal.completion_percent,
    )


@router.post(
    "/api/projects/{project_id}/agent-execution/requests/propose",
    response_model=ExecutionRequestDetail,
    status_code=status.HTTP_201_CREATED,
)
async def propose_request(
    project_id: str,
    body: ProposeExecutionRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create an execution request."""
    try:
        req = await propose_execution_request(
            db, project_id, body.title, body.action_type,
            body.source_snapshot_id, current_user,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    if req is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return ExecutionRequestDetail.model_validate(req)


@router.get(
    "/api/projects/{project_id}/agent-execution/requests",
    response_model=list[ExecutionRequestListItem],
)
async def list_project_requests(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List execution requests for a project."""
    reqs = await list_requests(db, project_id, current_user)
    return [ExecutionRequestListItem.model_validate(r) for r in reqs]


@router.get(
    "/api/agent-execution/requests/{request_id}",
    response_model=ExecutionRequestDetail,
)
async def get_request(
    request_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get execution request detail."""
    req = await get_request_detail(db, request_id, current_user)
    if req is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")
    return ExecutionRequestDetail.model_validate(req)


@router.patch(
    "/api/agent-execution/requests/{request_id}/inputs",
    response_model=ExecutionRequestDetail,
)
async def update_inputs(
    request_id: str,
    body: UpdateInputsRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update inputs on an execution request."""
    try:
        req = await update_request_inputs(
            db, request_id, body.inputs, body.runtime_input_summary, current_user,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    if req is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")
    return ExecutionRequestDetail.model_validate(req)


@router.post(
    "/api/agent-execution/requests/{request_id}/approve",
    response_model=ExecutionRequestDetail,
)
async def approve(
    request_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Approve an execution request. Does not execute."""
    try:
        req = await approve_request(db, request_id, current_user)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    if req is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")
    return ExecutionRequestDetail.model_validate(req)


@router.post(
    "/api/agent-execution/requests/{request_id}/reject",
    response_model=ExecutionRequestDetail,
)
async def reject(
    request_id: str,
    body: RejectRequest = RejectRequest(),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Reject an execution request."""
    try:
        req = await reject_request(db, request_id, body.reason, current_user)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    if req is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")
    return ExecutionRequestDetail.model_validate(req)


@router.post(
    "/api/agent-execution/requests/{request_id}/execute",
    response_model=ExecutionRequestDetail,
)
async def execute(
    request_id: str,
    body: ExecuteRequest = ExecuteRequest(),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Execute an approved request."""
    try:
        req = await execute_request(db, request_id, body.runtime_inputs, current_user)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    if req is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")
    return ExecutionRequestDetail.model_validate(req)


@router.post(
    "/api/agent-execution/requests/{request_id}/cancel",
    response_model=ExecutionRequestDetail,
)
async def cancel(
    request_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Cancel an execution request."""
    try:
        req = await cancel_request(db, request_id, current_user)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    if req is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")
    return ExecutionRequestDetail.model_validate(req)
