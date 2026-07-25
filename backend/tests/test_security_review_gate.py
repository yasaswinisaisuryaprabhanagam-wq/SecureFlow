"""Tests for the deterministic security gate evaluator."""

import pytest

from app.agents.security_review_schemas import (
    ChecklistItem,
    Finding,
    ReviewScope,
    RiskAssessment,
    SecurityChecklist,
    SecurityReviewAgentOutput,
    SecurityTestPlan,
)
from app.security_reviews.gate import GateResult, evaluate_security_gate


def _make_checklist(**overrides) -> SecurityChecklist:
    default_item = ChecklistItem(status="pass", notes=[])
    fields = {
        "authentication": default_item,
        "authorization": default_item,
        "input_validation": default_item,
        "data_protection": default_item,
        "audit_logging": default_item,
        "privacy": default_item,
        "secrets_management": default_item,
        "api_security": default_item,
        "deployment_security": default_item,
        "testing": default_item,
    }
    fields.update(overrides)
    return SecurityChecklist(**fields)


def _make_output(findings: list[Finding] | None = None, checklist: SecurityChecklist | None = None) -> SecurityReviewAgentOutput:
    return SecurityReviewAgentOutput(
        summary="Test review",
        review_scope=ReviewScope(),
        risk_assessment=RiskAssessment(overall_risk="low", rationale="Test rationale"),
        findings=findings or [],
        checklist=checklist or _make_checklist(),
        required_before_development=[],
        recommended_before_deployment=[],
        security_test_plan=SecurityTestPlan(),
        open_questions=[],
        human_review_notes=[],
    )


def _make_finding(severity: str) -> Finding:
    return Finding(
        id="SEC-001",
        title="Test Finding",
        category="authentication",
        severity=severity,
        affected_area="Test area",
        evidence="Test evidence",
        risk="Test risk",
        recommendation="Test recommendation",
    )


class TestSecurityGate:
    def test_no_findings_returns_pass(self):
        output = _make_output(findings=[])
        assert evaluate_security_gate(output) == GateResult.passed

    def test_low_finding_returns_pass(self):
        output = _make_output(findings=[_make_finding("low")])
        assert evaluate_security_gate(output) == GateResult.passed

    def test_info_finding_returns_pass(self):
        output = _make_output(findings=[_make_finding("info")])
        assert evaluate_security_gate(output) == GateResult.passed

    def test_medium_finding_returns_conditional_pass(self):
        output = _make_output(findings=[_make_finding("medium")])
        assert evaluate_security_gate(output) == GateResult.conditional_pass

    def test_high_finding_returns_fail(self):
        output = _make_output(findings=[_make_finding("high")])
        assert evaluate_security_gate(output) == GateResult.fail

    def test_blocker_finding_returns_fail(self):
        output = _make_output(findings=[_make_finding("blocker")])
        assert evaluate_security_gate(output) == GateResult.fail

    def test_checklist_needs_human_review_returns_needs_human_review(self):
        checklist = _make_checklist(
            authentication=ChecklistItem(status="needs_human_review", notes=["Uncertain"])
        )
        output = _make_output(checklist=checklist)
        assert evaluate_security_gate(output) == GateResult.needs_human_review

    def test_blocker_overrides_needs_human_review(self):
        checklist = _make_checklist(
            authentication=ChecklistItem(status="needs_human_review", notes=[])
        )
        output = _make_output(
            findings=[_make_finding("blocker")],
            checklist=checklist,
        )
        assert evaluate_security_gate(output) == GateResult.fail

    def test_high_overrides_needs_human_review(self):
        checklist = _make_checklist(
            authorization=ChecklistItem(status="needs_human_review", notes=[])
        )
        output = _make_output(
            findings=[_make_finding("high")],
            checklist=checklist,
        )
        assert evaluate_security_gate(output) == GateResult.fail

    def test_mixed_low_and_medium_returns_conditional_pass(self):
        output = _make_output(findings=[
            _make_finding("low"),
            _make_finding("medium"),
        ])
        assert evaluate_security_gate(output) == GateResult.conditional_pass

    def test_needs_human_review_overrides_medium(self):
        """Checklist needs_human_review takes priority over medium findings."""
        checklist = _make_checklist(
            authentication=ChecklistItem(status="needs_human_review", notes=["Uncertain"])
        )
        output = _make_output(
            findings=[_make_finding("medium")],
            checklist=checklist,
        )
        assert evaluate_security_gate(output) == GateResult.needs_human_review
