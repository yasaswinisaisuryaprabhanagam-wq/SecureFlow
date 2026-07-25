"""Tests for Code Review Agent output Pydantic schema validation."""

import pytest
from pydantic import ValidationError

from app.agents.code_review_schemas import (
    AcceptanceCriterionAlignment,
    AlignmentStatus,
    ChecklistStatus,
    CodeReviewAgentOutput,
    CriterionStatus,
    DevelopmentPlanAlignment,
    Finding,
    FindingCategory,
    FindingSeverity,
    OverallAssessment,
    RecommendedFollowup,
    ReviewChecklist,
    ReviewScope,
    RiskLevel,
    SecurityReviewAlignment,
    QATestAssessment,
    QATestAssessmentStatus,
)


def _minimal_output(**overrides) -> dict:
    """Return a minimal valid CodeReviewAgentOutput dict."""
    base = {
        "summary": "Review completed.",
        "review_scope": {
            "diff_files_reviewed": ["file.py"],
            "artifacts_reviewed": ["planning_draft"],
            "lines_changed_summary": "1 file, 5 added",
            "limitations": [],
        },
        "overall_assessment": {
            "risk_level": "low",
            "rationale": "No issues found.",
        },
        "findings": [],
        "acceptance_criteria_alignment": [],
        "development_plan_alignment": {
            "status": "aligned",
            "matched_items": [],
            "missing_items": [],
            "extra_scope_detected": [],
        },
        "security_review_alignment": {
            "status": "aligned",
            "addressed_security_items": [],
            "missing_security_items": [],
            "new_security_concerns": [],
        },
        "test_assessment": {
            "status": "adequate",
            "tests_observed_in_diff": [],
            "missing_tests": [],
            "recommended_tests": [],
        },
        "review_checklist": {
            "correctness": "pass",
            "security": "pass",
            "tests": "pass",
            "maintainability": "pass",
            "scope_control": "pass",
        },
        "required_before_merge": [],
        "recommended_followups": [],
        "human_review_notes": [],
    }
    base.update(overrides)
    return base


def test_valid_full_output():
    data = _minimal_output()
    output = CodeReviewAgentOutput.model_validate(data)
    assert output.summary == "Review completed."
    assert output.overall_assessment.risk_level == RiskLevel.low


def test_missing_summary_fails():
    data = _minimal_output()
    del data["summary"]
    with pytest.raises(ValidationError):
        CodeReviewAgentOutput.model_validate(data)


def test_empty_summary_fails():
    data = _minimal_output(summary="")
    with pytest.raises(ValidationError):
        CodeReviewAgentOutput.model_validate(data)


def test_invalid_risk_level_fails():
    data = _minimal_output()
    data["overall_assessment"]["risk_level"] = "extreme"
    with pytest.raises(ValidationError):
        CodeReviewAgentOutput.model_validate(data)


def test_valid_risk_levels():
    for level in ("low", "medium", "high", "critical"):
        data = _minimal_output()
        data["overall_assessment"]["risk_level"] = level
        output = CodeReviewAgentOutput.model_validate(data)
        assert output.overall_assessment.risk_level.value == level


def test_invalid_finding_severity_fails():
    data = _minimal_output(findings=[{
        "id": "CR-001", "severity": "catastrophic", "category": "security",
        "title": "Test", "evidence": "e", "impact": "i", "recommendation": "r",
    }])
    with pytest.raises(ValidationError):
        CodeReviewAgentOutput.model_validate(data)


def test_valid_finding_severities():
    for sev in ("blocker", "major", "minor", "quick_win", "observation"):
        data = _minimal_output(findings=[{
            "id": "CR-001", "severity": sev, "category": "security",
            "title": "Test", "evidence": "e", "impact": "i", "recommendation": "r",
        }])
        output = CodeReviewAgentOutput.model_validate(data)
        assert output.findings[0].severity.value == sev


def test_invalid_finding_category_fails():
    data = _minimal_output(findings=[{
        "id": "CR-001", "severity": "minor", "category": "unknown_category",
        "title": "Test", "evidence": "e", "impact": "i", "recommendation": "r",
    }])
    with pytest.raises(ValidationError):
        CodeReviewAgentOutput.model_validate(data)


def test_invalid_checklist_status_fails():
    data = _minimal_output()
    data["review_checklist"]["correctness"] = "invalid_status"
    with pytest.raises(ValidationError):
        CodeReviewAgentOutput.model_validate(data)


def test_valid_checklist_statuses():
    for status in ("pass", "gap", "not_verifiable", "needs_human_review"):
        data = _minimal_output()
        data["review_checklist"]["correctness"] = status
        output = CodeReviewAgentOutput.model_validate(data)
        assert output.review_checklist.correctness.value == status


def test_line_anchor_must_be_positive():
    data = _minimal_output(findings=[{
        "id": "CR-001", "severity": "minor", "category": "security",
        "title": "Test", "evidence": "e", "impact": "i", "recommendation": "r",
        "line_anchor": 0,
    }])
    with pytest.raises(ValidationError):
        CodeReviewAgentOutput.model_validate(data)


def test_valid_line_anchor():
    data = _minimal_output(findings=[{
        "id": "CR-001", "severity": "minor", "category": "security",
        "title": "Test", "evidence": "e", "impact": "i", "recommendation": "r",
        "line_anchor": 42,
    }])
    output = CodeReviewAgentOutput.model_validate(data)
    assert output.findings[0].line_anchor == 42


def test_missing_required_field_in_finding():
    data = _minimal_output(findings=[{
        "id": "CR-001", "severity": "minor",
        # missing category, title, evidence, impact, recommendation
    }])
    with pytest.raises(ValidationError):
        CodeReviewAgentOutput.model_validate(data)


def test_empty_finding_title_fails():
    data = _minimal_output(findings=[{
        "id": "CR-001", "severity": "minor", "category": "security",
        "title": "", "evidence": "e", "impact": "i", "recommendation": "r",
    }])
    with pytest.raises(ValidationError):
        CodeReviewAgentOutput.model_validate(data)


def test_invalid_alignment_status_fails():
    data = _minimal_output()
    data["development_plan_alignment"]["status"] = "bad_status"
    with pytest.raises(ValidationError):
        CodeReviewAgentOutput.model_validate(data)


def test_invalid_test_assessment_status_fails():
    data = _minimal_output()
    data["test_assessment"]["status"] = "excellent"
    with pytest.raises(ValidationError):
        CodeReviewAgentOutput.model_validate(data)


def test_invalid_criterion_status_fails():
    data = _minimal_output(acceptance_criteria_alignment=[{
        "criterion": "Test", "status": "invalid", "evidence": "e",
    }])
    with pytest.raises(ValidationError):
        CodeReviewAgentOutput.model_validate(data)
