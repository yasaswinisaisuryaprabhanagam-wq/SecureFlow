"""Pydantic schemas for Agent Execution Request API."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class ProposeExecutionRequest(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    action_type: str = Field(min_length=1, max_length=100)
    source_snapshot_id: Optional[str] = None


class UpdateInputsRequest(BaseModel):
    inputs: dict = Field(default_factory=dict)
    runtime_input_summary: Optional[dict] = None


class RejectRequest(BaseModel):
    reason: Optional[str] = Field(None, max_length=2000)


class ExecuteRequest(BaseModel):
    runtime_inputs: Optional[dict] = None


class ExecutionRequestListItem(BaseModel):
    id: str
    project_id: str
    action_type: str
    specialist_agent: str
    target_stage: str
    title: str
    status: str
    result_artifact_type: Optional[str]
    result_artifact_id: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ExecutionRequestDetail(BaseModel):
    id: str
    project_id: str
    owner_id: str
    source_snapshot_id: Optional[str]
    action_type: str
    specialist_agent: str
    target_stage: str
    title: str
    status: str
    required_inputs_json: Optional[str]
    provided_inputs_json: Optional[str]
    sensitive_input_policy_json: Optional[str]
    prerequisite_summary_json: Optional[str]
    deterministic_state_json: Optional[str]
    stale_reason: Optional[str]
    result_artifact_type: Optional[str]
    result_artifact_id: Optional[str]
    result_summary_json: Optional[str]
    failure_reason: Optional[str]
    approved_by_user_id: Optional[str]
    rejected_by_user_id: Optional[str]
    executed_by_user_id: Optional[str]
    cancelled_by_user_id: Optional[str]
    created_at: datetime
    updated_at: datetime
    inputs_updated_at: Optional[datetime]
    approved_at: Optional[datetime]
    rejected_at: Optional[datetime]
    executing_at: Optional[datetime]
    executed_at: Optional[datetime]
    failed_at: Optional[datetime]
    cancelled_at: Optional[datetime]
    stale_at: Optional[datetime]

    model_config = {"from_attributes": True}


class NextExecutableAction(BaseModel):
    is_executable: bool
    action_type: Optional[str] = None
    specialist_agent: Optional[str] = None
    target_stage: Optional[str] = None
    label: Optional[str] = None
    description: Optional[str] = None
    required_inputs: Optional[list[dict]] = None
    prerequisites: Optional[list[str]] = None
    security_notes: Optional[list[str]] = None
    navigation_guidance: Optional[str] = None
    current_stage: str
    lifecycle_status: str
    gate_result: str
    completion_percent: int
