"""Orchestration API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models import User
from app.orchestration.schemas import (
    GenerateSnapshotRequest,
    OrchestrationSnapshotListItem,
    OrchestrationSnapshotResponse,
    OrchestrationStateResponse,
)
from app.orchestration.service import (
    acknowledge_snapshot,
    archive_snapshot,
    generate_orchestration_snapshot,
    get_orchestration_state,
    get_snapshot_for_user,
    list_orchestration_snapshots,
)
from app.security.dependencies import get_current_user


def _get_orchestrator_provider():
    """Build the orchestrator LLM provider from config."""
    if settings.llm_provider == "mock":
        from app.agents.llm_provider import MockOrchestratorLLMProvider

        return MockOrchestratorLLMProvider()
    else:
        from app.agents.llm_provider import OpenAICompatibleOrchestratorLLMProvider

        return OpenAICompatibleOrchestratorLLMProvider(
            base_url=settings.llm_base_url,
            api_key=settings.llm_api_key,
            model=settings.llm_model,
            timeout=settings.llm_timeout_seconds,
        )


router = APIRouter(tags=["orchestration"])


@router.get(
    "/api/projects/{project_id}/orchestration/state",
    response_model=OrchestrationStateResponse,
)
async def get_project_orchestration_state(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get deterministic SDLC state for a project. No LLM call, no snapshot created."""
    state = await get_orchestration_state(db, project_id, current_user)
    if state is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
        )
    return state


@router.post(
    "/api/projects/{project_id}/orchestration/snapshots/generate",
    response_model=OrchestrationSnapshotResponse,
    status_code=status.HTTP_201_CREATED,
)
async def generate_snapshot_endpoint(
    project_id: str,
    request: GenerateSnapshotRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Generate an orchestration snapshot with deterministic state + optional LLM guidance."""
    provider = _get_orchestrator_provider()
    provider_name = settings.llm_provider
    model_name = settings.llm_model

    snapshot = await generate_orchestration_snapshot(
        db=db,
        project_id=project_id,
        title=request.title.strip(),
        user=current_user,
        provider=provider,
        provider_name=provider_name,
        model_name=model_name,
    )
    if snapshot is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
        )
    return OrchestrationSnapshotResponse.model_validate(snapshot)


@router.get(
    "/api/projects/{project_id}/orchestration/snapshots",
    response_model=list[OrchestrationSnapshotListItem],
)
async def list_snapshots_endpoint(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List orchestration snapshots for a project."""
    snapshots = await list_orchestration_snapshots(db, project_id, current_user)
    return [OrchestrationSnapshotListItem.model_validate(s) for s in snapshots]


@router.get(
    "/api/orchestration/snapshots/{snapshot_id}",
    response_model=OrchestrationSnapshotResponse,
)
async def get_snapshot_endpoint(
    snapshot_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get an orchestration snapshot by ID."""
    snapshot = await get_snapshot_for_user(db, snapshot_id, current_user)
    if snapshot is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Snapshot not found"
        )
    return OrchestrationSnapshotResponse.model_validate(snapshot)


@router.post(
    "/api/orchestration/snapshots/{snapshot_id}/acknowledge",
    response_model=OrchestrationSnapshotResponse,
)
async def acknowledge_snapshot_endpoint(
    snapshot_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Acknowledge a generated snapshot. Does not approve specialist artifacts."""
    try:
        snapshot = await acknowledge_snapshot(db, snapshot_id, current_user)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)
        )
    if snapshot is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Snapshot not found"
        )
    return OrchestrationSnapshotResponse.model_validate(snapshot)


@router.post(
    "/api/orchestration/snapshots/{snapshot_id}/archive",
    response_model=OrchestrationSnapshotResponse,
)
async def archive_snapshot_endpoint(
    snapshot_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Archive a generated or acknowledged snapshot. Does not delete specialist artifacts."""
    try:
        snapshot = await archive_snapshot(db, snapshot_id, current_user)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)
        )
    if snapshot is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Snapshot not found"
        )
    return OrchestrationSnapshotResponse.model_validate(snapshot)
