"""Pydantic schemas for Planning Agent structured output."""

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class RiskImpact(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class SecurityCategory(str, Enum):
    authentication = "authentication"
    authorization = "authorization"
    input_validation = "input_validation"
    data_protection = "data_protection"
    audit_logging = "audit_logging"
    privacy = "privacy"
    secrets = "secrets"
    dependency_security = "dependency_security"
    other = "other"


class Persona(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=1000)
    primary_needs: list[str] = Field(default_factory=list)


class Risk(BaseModel):
    risk: str = Field(min_length=1, max_length=500)
    impact: RiskImpact
    mitigation: str = Field(min_length=1, max_length=1000)


class SecurityConsiderations(BaseModel):
    sensitive_data: list[str] = Field(default_factory=list)
    roles: list[str] = Field(default_factory=list)
    authorization_boundaries: list[str] = Field(default_factory=list)
    abuse_cases: list[str] = Field(default_factory=list)
    audit_requirements: list[str] = Field(default_factory=list)
    privacy_concerns: list[str] = Field(default_factory=list)
    security_acceptance_criteria: list[str] = Field(default_factory=list)


class StorySecurityRequirement(BaseModel):
    category: SecurityCategory
    requirement: str = Field(min_length=1, max_length=1000)


class Story(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    user_story: str = Field(min_length=1, max_length=1000)
    acceptance_criteria: list[str] = Field(default_factory=list)
    security_requirements: list[StorySecurityRequirement] = Field(default_factory=list)
    suggested_tasks: list[str] = Field(default_factory=list)


class Epic(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    description: str = Field(min_length=1, max_length=2000)
    stories: list[Story] = Field(default_factory=list)


class DesignHandoff(BaseModel):
    context: str = Field(min_length=1, max_length=3000)
    important_decisions_needed: list[str] = Field(default_factory=list)
    suggested_architecture_topics: list[str] = Field(default_factory=list)
    data_model_notes: list[str] = Field(default_factory=list)
    api_notes: list[str] = Field(default_factory=list)
    security_design_focus: list[str] = Field(default_factory=list)


class PlanningAgentOutput(BaseModel):
    """Validated structured output from the Planning Agent."""

    summary: str = Field(min_length=1, max_length=5000)
    goals: list[str] = Field(min_length=1)
    non_goals: list[str] = Field(default_factory=list)
    personas: list[Persona] = Field(min_length=1)
    assumptions: list[str] = Field(default_factory=list)
    risks: list[Risk] = Field(default_factory=list)
    security_considerations: SecurityConsiderations
    epics: list[Epic] = Field(min_length=1)
    open_questions: list[str] = Field(default_factory=list)
    design_handoff: DesignHandoff
