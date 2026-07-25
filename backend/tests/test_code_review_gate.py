"""Tests for deterministic Code Review gate evaluator."""

import pytest

from app.agents.code_review_schemas import (
    CodeReviewAgentOutput,
    DevelopmentPlanAlignment,
    OverallAssessment,
    ReviewChecklist,
    ReviewScope,
    SecurityReviewAlignment,
    QATestAssessment,
)
from app.code_reviews.gate import CodeReviewGate, evaluate_code_review_gate


def _make_output(
    findings=None,
    checklist_overrides=None,
) -> CodeReviewAgentOutput:
    checklist = {
        "correctness": "pass",
        "security": "pass",
        "tests": "pass",
        "maintainability": "pass",
        "scope_control": "pass",
    }
    if checklist_overrides:
        checklist.update(checklist_overrides)

    return CodeReviewAgentOutput.model_validate({
        "summary": "Test review",
        "review_scope": {
            "diff_files_reviewed": ["f.py"],
            "artifacts_reviewed": ["planning_draft"],
            "lines_changed_summary": "1 file, 1 added",
            "limitations": [],
        },
        "overall_assessment": {
            "risk_level": "low",
            "rationale": "Test.",
        },
        "findings": findings or [],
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
        "review_checklist": checklist,
        "required_before_merge": [],
        "recommended_followups": [],
        "human_review_notes": [],
    })


def _finding(severity: str, id_: str = "CR-001") -> dict:
    return {
        "id": id_,
        "severity": severity,
        "category": "correctness",
        "title": f"Test {severity} finding",
        "evidence": "e",
        "impact": "i",
        "recommendation": "r",
    }


def test_no_findings_returns_pass():
    output = _make_output()
    result = evaluate_code_review_gate(output)
    assert result.gate == CodeReviewGate.passed
    assert result.allows_approval


def test_only_observation_returns_pass():
    output = _make_output(findings=[_finding("observation")])
    result = evaluate_code_review_gate(output)
    assert result.gate == CodeReviewGate.passed


def test_only_quick_win_returns_pass():
    output = _make_output(findings=[_finding("quick_win")])
    result = evaluate_code_review_gate(output)
    assert result.gate == CodeReviewGate.passed


def test_only_minor_returns_pass():
    output = _make_output(findings=[_finding("minor")])
    result = evaluate_code_review_gate(output)
    assert result.gate == CodeReviewGate.passed


def test_major_returns_changes_requested():
    output = _make_output(findings=[_finding("major")])
    result = evaluate_code_review_gate(output)
    assert result.gate == CodeReviewGate.changes_requested
    assert not result.allows_approval


def test_blocker_returns_blocked():
    output = _make_output(findings=[_finding("blocker")])
    result = evaluate_code_review_gate(output)
    assert result.gate == CodeReviewGate.blocked
    assert not result.allows_approval


def test_checklist_gap_returns_changes_requested():
    output = _make_output(checklist_overrides={"security": "gap"})
    result = evaluate_code_review_gate(output)
    assert result.gate == CodeReviewGate.changes_requested


def test_checklist_needs_human_review():
    output = _make_output(checklist_overrides={"tests": "needs_human_review"})
    result = evaluate_code_review_gate(output)
    assert result.gate == CodeReviewGate.needs_human_review


def test_blocker_overrides_needs_human_review():
    """Blocker should win over checklist needs_human_review."""
    output = _make_output(
        findings=[_finding("blocker")],
        checklist_overrides={"tests": "needs_human_review"},
    )
    result = evaluate_code_review_gate(output)
    assert result.gate == CodeReviewGate.blocked


def test_major_overrides_needs_human_review():
    """Major finding should produce changes_requested even when checklist needs_human_review."""
    output = _make_output(
        findings=[_finding("major")],
        checklist_overrides={"tests": "needs_human_review"},
    )
    result = evaluate_code_review_gate(output)
    assert result.gate == CodeReviewGate.changes_requested


def test_gap_overrides_needs_human_review():
    """Checklist gap should produce changes_requested even when another item needs_human_review."""
    output = _make_output(
        checklist_overrides={"security": "gap", "tests": "needs_human_review"},
    )
    result = evaluate_code_review_gate(output)
    assert result.gate == CodeReviewGate.changes_requested


def test_max_severity_tracked():
    output = _make_output(findings=[
        _finding("minor", id_="CR-001"),
        _finding("major", id_="CR-002"),
    ])
    result = evaluate_code_review_gate(output)
    assert result.max_severity.value == "major"
