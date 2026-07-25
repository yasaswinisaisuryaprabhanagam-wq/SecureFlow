"""Pydantic schemas for Code Review API."""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class GenerateCodeReviewRequest(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    diff_text: str = Field(min_length=1)


class CodeReviewArtifactResponse(BaseModel):
    id: str
    project_id: str
    development_plan_id: str
    planning_draft_id: Optional[str] = None
    design_artifact_id: Optional[str] = None
    security_review_id: Optional[str] = None
    title: str
    status: str
    gate_result: Optional[str] = None
    max_severity: Optional[str] = None
    diff_hash: Optional[str] = None
    diff_summary: Optional[dict[str, Any]] = None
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


class CodeReviewListItem(BaseModel):
    id: str
    project_id: str
    development_plan_id: str
    title: str
    status: str
    gate_result: Optional[str] = None
    max_severity: Optional[str] = None
    diff_hash: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
