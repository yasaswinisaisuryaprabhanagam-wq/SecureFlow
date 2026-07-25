"""Pydantic schemas for Deployment Readiness API."""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


class GenerateDeploymentReadinessRequest(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    target_environment: str = Field(default="unknown", max_length=50)
    release_notes: str = Field(default="", max_length=5000)
    diff_text: str = Field(min_length=1, max_length=60000)


class DeploymentReadinessArtifactResponse(BaseModel):
    id: str
    project_id: str
    planning_draft_id: Optional[str] = None
    design_artifact_id: Optional[str] = None
    security_review_id: Optional[str] = None
    development_plan_id: str
    code_review_id: str
    test_plan_id: str
    security_test_plan_id: str
    title: str
    target_environment: Optional[str] = None
    status: str
    readiness_result: Optional[str] = None
    deployment_gate_result: Optional[str] = None
    code_review_gate_result: Optional[str] = None
    security_test_plan_gate_result: Optional[str] = None
    diff_hash: Optional[str] = None
    diff_summary: Optional[dict[str, Any]] = None
    deployment_focus: Optional[dict[str, Any]] = None
    output: Optional[dict[str, Any]] = None
    error_message: Optional[str] = None
    llm_provider: str
    llm_model: str
    prompt_version: str
    created_at: datetime
    updated_at: datetime
    approved_at: Optional[datetime] = None
    rejected_at: Optional[datetime] = None


class DeploymentReadinessListItem(BaseModel):
    id: str
    project_id: str
    security_test_plan_id: str
    title: str
    target_environment: Optional[str] = None
    status: str
    readiness_result: Optional[str] = None
    deployment_gate_result: Optional[str] = None
    code_review_gate_result: Optional[str] = None
    security_test_plan_gate_result: Optional[str] = None
    diff_hash: Optional[str] = None
    created_at: datetime
    updated_at: datetime
