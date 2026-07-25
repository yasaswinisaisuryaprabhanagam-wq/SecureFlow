"""Pydantic schemas for release governance API."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class ProposeReleaseRequest(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    target_environment: str = Field(min_length=1, max_length=50)
    release_version: str = Field(min_length=1, max_length=100)
    release_notes: Optional[str] = Field(None, max_length=5000)


class RejectReleaseRequest(BaseModel):
    reason: Optional[str] = Field(None, max_length=2000)


class ReleasePostureResponse(BaseModel):
    project_id: str
    eligibility_status: str
    blockers: list[dict] = Field(default_factory=list)
    warnings: list[dict] = Field(default_factory=list)
    safe_context: dict = Field(default_factory=dict)
    total_proposals: int = 0
    approved_count: int = 0
    rejected_count: int = 0
    safe_summary: str = ""


class ReleaseProposalListItem(BaseModel):
    id: str
    project_id: str
    title: str
    status: str
    release_version: str
    target_environment: str
    eligibility_status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ReleaseProposalDetail(BaseModel):
    id: str
    project_id: str
    owner_id: str
    title: str
    status: str
    release_version: str
    target_environment: str
    eligibility_status: str
    eligibility_reasons_json: Optional[str]
    blockers_json: Optional[str]
    warnings_json: Optional[str]
    safe_context_json: Optional[str]
    release_notes: Optional[str]
    approved_by_user_id: Optional[str]
    rejected_by_user_id: Optional[str]
    rejection_reason: Optional[str]
    created_at: datetime
    updated_at: datetime
    approved_at: Optional[datetime]
    rejected_at: Optional[datetime]
    acknowledged_at: Optional[datetime]

    model_config = {"from_attributes": True}


class ReleaseHistoryItem(BaseModel):
    id: str
    release_proposal_id: str
    event_type: str
    actor_user_id: str
    message: str
    created_at: datetime

    model_config = {"from_attributes": True}
