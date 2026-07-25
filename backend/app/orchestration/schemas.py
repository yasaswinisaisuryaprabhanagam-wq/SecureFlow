"""Pydantic schemas for Orchestration Snapshot API requests and responses."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class GenerateSnapshotRequest(BaseModel):
    title: str = Field(min_length=1, max_length=300)


class OrchestrationSnapshotListItem(BaseModel):
    id: str
    project_id: str
    title: str
    status: str
    current_stage: str
    lifecycle_status: str
    gate_result: str
    next_action_type: Optional[str]
    completion_percent: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class OrchestrationSnapshotResponse(BaseModel):
    id: str
    project_id: str
    title: str
    status: str
    current_stage: str
    lifecycle_status: str
    gate_result: str
    next_action_type: Optional[str]
    completion_percent: int
    state_json: Optional[str]
    output_json: Optional[str]
    llm_provider: str
    llm_model: str
    prompt_version: str
    error_message: Optional[str]
    created_at: datetime
    updated_at: datetime
    acknowledged_at: Optional[datetime]
    archived_at: Optional[datetime]

    model_config = {"from_attributes": True}


class OrchestrationStateResponse(BaseModel):
    """Lightweight deterministic state without creating a snapshot."""
    current_stage: str
    lifecycle_status: str
    gate_result: str
    next_action_type: Optional[str]
    completion_percent: int
    stage_results: list[dict]
    canonical_chain: dict
    next_recommended_action: Optional[dict]
    available_actions: list[dict]
    blocked_actions: list[dict]
    security_summary: dict
