"""Pydantic schemas for policy API responses."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class PolicyBlockerItem(BaseModel):
    code: str
    message: str
    category: str


class PolicyWarningItem(BaseModel):
    code: str
    message: str
    category: str


class PolicyEvaluateRequest(BaseModel):
    action_name: str = Field(min_length=1, max_length=100)
    resource_type: str = Field(min_length=1, max_length=100)
    resource_id: Optional[str] = None
    payload: Optional[dict] = None


class PolicyEvaluateResponse(BaseModel):
    summary: str
    project_id: str
    action_name: str
    resource_type: str
    resource_id: Optional[str] = None
    effect: str
    decision_code: str
    reason_summary: str
    blockers: list[PolicyBlockerItem] = Field(default_factory=list)
    warnings: list[PolicyWarningItem] = Field(default_factory=list)
    safe_context: dict = Field(default_factory=dict)
    recommendations: list[str] = Field(default_factory=list)
    policy_version: str = "v1"


class PolicyPostureResponse(BaseModel):
    project_id: str
    owner_id: str
    policy_version: str
    total_decisions: int = 0
    recent_denials: int = 0
    recent_allows: int = 0
    recent_reviews: int = 0
    safe_summary: str = ""


class PolicyDecisionListItem(BaseModel):
    id: str
    project_id: str
    action_name: str
    resource_type: str
    resource_id: Optional[str]
    effect: str
    decision_code: str
    reason_summary: str
    policy_version: str
    created_at: datetime

    model_config = {"from_attributes": True}


class PolicyDecisionDetail(BaseModel):
    id: str
    project_id: str
    owner_id: str
    actor_user_id: str
    action_name: str
    resource_type: str
    resource_id: Optional[str]
    effect: str
    decision_code: str
    reason_summary: str
    blockers_json: Optional[str]
    warnings_json: Optional[str]
    safe_context_json: Optional[str]
    policy_version: str
    created_at: datetime
    is_final: bool

    model_config = {"from_attributes": True}
