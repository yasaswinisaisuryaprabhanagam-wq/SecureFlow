"""Pydantic schemas for Security Design Review Agent structured output."""

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class FindingSeverity(str, Enum):
    blocker = "blocker"
    high = "high"
    medium = "medium"
    low = "low"
    info = "info"


class FindingCategory(str, Enum):
    authentication = "authentication"
    authorization = "authorization"
    input_validation = "input_validation"
    data_protection = "data_protection"
    audit_logging = "audit_logging"
    privacy = "privacy"
    secrets_management = "secrets_management"
    api_security = "api_security"
    dependency_security = "dependency_security"
    threat_model = "threat_model"
    deployment_security = "deployment_security"
    observability = "observability"
    other = "other"


class ChecklistStatus(str, Enum):
    passed = "pass"
    gap = "gap"
    not_applicable = "not_applicable"
    needs_human_review = "needs_human_review"


class OverallRisk(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


# --- Sub-models ---


class ReviewScope(BaseModel):
    project_context_reviewed: bool = True
    planning_context_reviewed: bool = True
    design_artifact_reviewed: bool = True
    notes: list[str] = Field(default_factory=list)


class RiskAssessment(BaseModel):
    overall_risk: OverallRisk
    rationale: str = Field(min_length=1, max_length=3000)
    top_risks: list[str] = Field(default_factory=list)


class Finding(BaseModel):
    id: str = Field(min_length=1, max_length=20)
    title: str = Field(min_length=1, max_length=500)
    category: FindingCategory
    severity: FindingSeverity
    affected_area: str = Field(min_length=1, max_length=500)
    evidence: str = Field(min_length=1, max_length=2000)
    risk: str = Field(min_length=1, max_length=1000)
    recommendation: str = Field(min_length=1, max_length=2000)
    security_acceptance_criteria: list[str] = Field(default_factory=list)
    test_recommendations: list[str] = Field(default_factory=list)


class ChecklistItem(BaseModel):
    status: ChecklistStatus
    notes: list[str] = Field(default_factory=list)


class SecurityChecklist(BaseModel):
    authentication: ChecklistItem
    authorization: ChecklistItem
    input_validation: ChecklistItem
    data_protection: ChecklistItem
    audit_logging: ChecklistItem
    privacy: ChecklistItem
    secrets_management: ChecklistItem
    api_security: ChecklistItem
    deployment_security: ChecklistItem
    testing: ChecklistItem


class RequiredAction(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    reason: str = Field(min_length=1, max_length=1000)
    maps_to_finding_id: str = Field(min_length=1, max_length=20)


class SecurityTestPlan(BaseModel):
    unit_tests: list[str] = Field(default_factory=list)
    integration_tests: list[str] = Field(default_factory=list)
    authorization_tests: list[str] = Field(default_factory=list)
    negative_tests: list[str] = Field(default_factory=list)
    audit_tests: list[str] = Field(default_factory=list)
    manual_tests: list[str] = Field(default_factory=list)


class SecurityReviewAgentOutput(BaseModel):
    """Validated structured output from the Security Design Review Agent."""

    summary: str = Field(min_length=1, max_length=5000)
    review_scope: ReviewScope
    risk_assessment: RiskAssessment
    findings: list[Finding] = Field(default_factory=list)
    checklist: SecurityChecklist
    required_before_development: list[RequiredAction] = Field(default_factory=list)
    recommended_before_deployment: list[RequiredAction] = Field(default_factory=list)
    security_test_plan: SecurityTestPlan
    open_questions: list[str] = Field(default_factory=list)
    human_review_notes: list[str] = Field(default_factory=list)
