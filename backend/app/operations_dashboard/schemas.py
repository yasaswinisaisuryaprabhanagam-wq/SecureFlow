"""Pydantic schemas for operations dashboard API."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class GenerateSnapshotRequest(BaseModel):
    title: str = Field(min_length=1, max_length=300)


class DashboardResponse(BaseModel):
    project_id: str
    health: dict
    metrics: dict
    compliance: dict
    blocked_items: list[dict] = Field(default_factory=list)
    safe_summary: str = ""


class SnapshotListItem(BaseModel):
    id: str
    project_id: str
    title: str
    status: str
    report_version: str
    created_at: datetime

    model_config = {"from_attributes": True}


class SnapshotDetail(BaseModel):
    id: str
    project_id: str
    owner_id: str
    title: str
    status: str
    report_version: str
    summary_json: Optional[str]
    metrics_json: Optional[str]
    compliance_json: Optional[str]
    health_json: Optional[str]
    blocked_items_json: Optional[str]
    created_at: datetime
    updated_at: datetime
    archived_at: Optional[datetime]

    model_config = {"from_attributes": True}
