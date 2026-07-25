"""Pydantic schemas for security review artifact API."""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class GenerateSecurityReviewRequest(BaseModel):
    title: str = Field(min_length=1, max_length=300)


class SecurityReviewArtifactResponse(BaseModel):
    id: str
    project_id: str
    design_artifact_id: str
    planning_draft_id: Optional[str] = None
    title: str
    status: str
    gate_result: Optional[str] = None
    overall_risk: Optional[str] = None
    output: Optional[dict[str, Any]] = None
    error_message: Optional[str] = None
    llm_provider: str
    llm_model: str
    prompt_version: str
    created_at: datetime
    updated_at: datetime
    approved_at: Optional[datetime] = None
    rejected_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class SecurityReviewListItem(BaseModel):
    id: str
    project_id: str
    design_artifact_id: str
    title: str
    status: str
    gate_result: Optional[str] = None
    overall_risk: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
