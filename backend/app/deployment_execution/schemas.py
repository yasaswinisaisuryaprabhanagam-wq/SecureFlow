"""Pydantic schemas for deployment execution governance API."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class ProposeDeploymentRequest(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    target_environment: str = Field(min_length=1, max_length=50)
    release_version: str = Field(min_length=1, max_length=100)
    execution_mode: str = Field(default="manual", max_length=50)
    release_notes: Optional[str] = Field(None, max_length=5000)


class RejectDeploymentRequest(BaseModel):
    reason: Optional[str] = Field(None, max_length=2000)


class DeploymentPostureResponse(BaseModel):
    project_id: str
    eligibility_status: str
    blockers: list[dict] = Field(default_factory=list)
    warnings: list[dict] = Field(default_factory=list)
    safe_context: dict = Field(default_factory=dict)
    total_proposals: int = 0
    completed_count: int = 0
    failed_count: int = 0
    safe_summary: str = ""


class DeploymentProposalListItem(BaseModel):
    id: str
    project_id: str
    title: str
    status: str
    release_version: str
    target_environment: str
    execution_mode: str
    eligibility_status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class DeploymentProposalDetail(BaseModel):
    id: str
    project_id: str
    owner_id: str
    title: str
    status: str
    release_version: str
    target_environment: str
    execution_mode: str
    eligibility_status: str
    eligibility_reasons_json: Optional[str]
    blockers_json: Optional[str]
    warnings_json: Optional[str]
    safe_context_json: Optional[str]
    release_notes: Optional[str]
    approved_by_user_id: Optional[str]
    rejected_by_user_id: Optional[str]
    rejection_reason: Optional[str]
    failure_reason: Optional[str]
    created_at: datetime
    updated_at: datetime
    approved_at: Optional[datetime]
    rejected_at: Optional[datetime]
    queued_at: Optional[datetime]
    executing_at: Optional[datetime]
    completed_at: Optional[datetime]
    failed_at: Optional[datetime]
    cancelled_at: Optional[datetime]

    model_config = {"from_attributes": True}


class DeploymentHistoryItem(BaseModel):
    id: str
    deployment_proposal_id: str
    event_type: str
    actor_user_id: str
    message: str
    created_at: datetime

    model_config = {"from_attributes": True}
