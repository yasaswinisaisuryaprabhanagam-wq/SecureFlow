"""Pydantic schemas for hardening API."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class GenerateHardeningRequest(BaseModel):
    title: str = Field(min_length=1, max_length=300)


class HardeningPostureResponse(BaseModel):
    project_id: str
    overall_status: str
    checks: list[dict] = Field(default_factory=list)
    regression: dict = Field(default_factory=dict)
    documentation: dict = Field(default_factory=dict)
    security: dict = Field(default_factory=dict)
    safe_context: dict = Field(default_factory=dict)
    recommendations: list[str] = Field(default_factory=list)
    safe_summary: str = ""


class HardeningSnapshotListItem(BaseModel):
    id: str
    project_id: str
    title: str
    status: str
    version: str
    created_at: datetime
    model_config = {"from_attributes": True}


class HardeningSnapshotDetail(BaseModel):
    id: str
    project_id: str
    owner_id: str
    title: str
    status: str
    version: str
    check_results_json: Optional[str]
    regression_results_json: Optional[str]
    doc_results_json: Optional[str]
    security_results_json: Optional[str]
    summary_json: Optional[str]
    created_at: datetime
    updated_at: datetime
    archived_at: Optional[datetime]
    model_config = {"from_attributes": True}
