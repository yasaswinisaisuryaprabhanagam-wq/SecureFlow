"""Pydantic schemas for Code Review Agent structured output."""

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class FindingSeverity(str, Enum):
    blocker = "blocker"
    major = "major"
    minor = "minor"
    quick_win = "quick_win"
    observation = "observation"


class FindingCategory(str, Enum):
    correctness = "correctness"
    acceptance_criteria = "acceptance_criteria"
    security = "security"
    authorization = "authorization"
    input_validation = "input_validation"
    data_protection = "data_protection"
    audit_logging = "audit_logging"
    tests = "tests"
    maintainability = "maintainability"
    performance = "performance"
    accessibility = "accessibility"
    documentation = "documentation"
    other = "other"


class RiskLevel(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class CriterionStatus(str, Enum):
    met = "met"
    partial = "partial"
    missing = "missing"
    not_verifiable = "not_verifiable"


class AlignmentStatus(str, Enum):
    aligned = "aligned"
    partially_aligned = "partially_aligned"
    misaligned = "misaligned"
    not_verifiable = "not_verifiable"


class QATestAssessmentStatus(str, Enum):
    adequate = "adequate"
    partial = "partial"
    missing = "missing"
    not_verifiable = "not_verifiable"


class ChecklistStatus(str, Enum):
    pass_ = "pass"
    gap = "gap"
    not_verifiable = "not_verifiable"
    needs_human_review = "needs_human_review"


class FollowupPriority(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


# --- Sub-models ---


class ReviewScope(BaseModel):
    diff_files_reviewed: list[str] = Field(default_factory=list)
    artifacts_reviewed: list[str] = Field(default_factory=list)
    lines_changed_summary: str = Field(min_length=1, max_length=2000)
    limitations: list[str] = Field(default_factory=list)


class OverallAssessment(BaseModel):
    risk_level: RiskLevel
    rationale: str = Field(min_length=1, max_length=3000)


class FindingMapping(BaseModel):
    development_plan_item: Optional[str] = None
    security_review_finding: Optional[str] = None
    acceptance_criterion: Optional[str] = None


class Finding(BaseModel):
    id: str = Field(min_length=1, max_length=20)
    severity: FindingSeverity
    category: FindingCategory
    title: str = Field(min_length=1, max_length=500)
    file_path: Optional[str] = Field(default=None, max_length=500)
    line_anchor: Optional[int] = Field(default=None, ge=1)
    changed_line_anchor: bool = False
    evidence: str = Field(min_length=1, max_length=3000)
    impact: str = Field(min_length=1, max_length=2000)
    recommendation: str = Field(min_length=1, max_length=2000)
    test_recommendations: list[str] = Field(default_factory=list)
    maps_to: Optional[FindingMapping] = None


class AcceptanceCriterionAlignment(BaseModel):
    criterion: str = Field(min_length=1, max_length=1000)
    status: CriterionStatus
    evidence: str = Field(min_length=1, max_length=2000)
    notes: list[str] = Field(default_factory=list)


class DevelopmentPlanAlignment(BaseModel):
    status: AlignmentStatus
    matched_items: list[str] = Field(default_factory=list)
    missing_items: list[str] = Field(default_factory=list)
    extra_scope_detected: list[str] = Field(default_factory=list)


class SecurityReviewAlignment(BaseModel):
    status: AlignmentStatus
    addressed_security_items: list[str] = Field(default_factory=list)
    missing_security_items: list[str] = Field(default_factory=list)
    new_security_concerns: list[str] = Field(default_factory=list)


class QATestAssessment(BaseModel):
    status: QATestAssessmentStatus
    tests_observed_in_diff: list[str] = Field(default_factory=list)
    missing_tests: list[str] = Field(default_factory=list)
    recommended_tests: list[str] = Field(default_factory=list)


class ReviewChecklist(BaseModel):
    correctness: ChecklistStatus
    security: ChecklistStatus
    tests: ChecklistStatus
    maintainability: ChecklistStatus
    scope_control: ChecklistStatus


class RequiredBeforeMerge(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    reason: str = Field(min_length=1, max_length=2000)
    maps_to_finding_id: Optional[str] = Field(default=None, max_length=20)


class RecommendedFollowup(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    reason: str = Field(min_length=1, max_length=2000)
    priority: FollowupPriority


class CodeReviewAgentOutput(BaseModel):
    """Validated structured output from the Code Review Agent."""

    summary: str = Field(min_length=1, max_length=5000)
    review_scope: ReviewScope
    overall_assessment: OverallAssessment
    findings: list[Finding] = Field(default_factory=list)
    acceptance_criteria_alignment: list[AcceptanceCriterionAlignment] = Field(default_factory=list)
    development_plan_alignment: DevelopmentPlanAlignment
    security_review_alignment: SecurityReviewAlignment
    test_assessment: QATestAssessment
    review_checklist: ReviewChecklist
    required_before_merge: list[RequiredBeforeMerge] = Field(default_factory=list)
    recommended_followups: list[RecommendedFollowup] = Field(default_factory=list)
    human_review_notes: list[str] = Field(default_factory=list)
