"""Pydantic schemas for Orchestrator Agent structured LLM guidance output.

These schemas validate the optional LLM guidance. They do NOT represent
the deterministic state — that comes from chain.py, state.py, and gate.py.
"""

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class RiskLevel(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"
    unknown = "unknown"


class HumanGuidance(BaseModel):
    plain_language_status: str = Field(min_length=1, max_length=2000)
    why_this_is_next: str = Field(min_length=1, max_length=2000)
    what_not_to_skip: list[str] = Field(default_factory=list)
    questions_for_human: list[str] = Field(default_factory=list)


class RiskSummary(BaseModel):
    overall_risk: RiskLevel = RiskLevel.unknown
    risk_drivers: list[str] = Field(default_factory=list)
    risk_reduction_next_steps: list[str] = Field(default_factory=list)


class SecuritySummary(BaseModel):
    security_gates_satisfied: list[str] = Field(default_factory=list)
    security_gates_pending: list[str] = Field(default_factory=list)
    security_blockers: list[str] = Field(default_factory=list)
    audit_notes: list[str] = Field(default_factory=list)


class OrchestratorGuidanceOutput(BaseModel):
    """Schema for the optional LLM guidance portion of orchestrator output.

    This is explanatory guidance only. It cannot override deterministic state.
    """
    human_guidance: HumanGuidance
    risk_summary: RiskSummary
    security_summary: SecuritySummary
    open_questions: list[str] = Field(default_factory=list)
