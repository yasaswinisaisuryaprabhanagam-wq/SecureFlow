"""Tests for the Security Review Agent schema validation."""

import pytest
from pydantic import ValidationError

from app.agents.security_review_schemas import (
    ChecklistItem,
    Finding,
    RequiredAction,
    ReviewScope,
    RiskAssessment,
    SecurityChecklist,
    SecurityReviewAgentOutput,
    SecurityTestPlan,
)


def _minimal_checklist() -> dict:
    item = {"status": "pass", "notes": []}
    return {
        "authentication": item,
        "authorization": item,
        "input_validation": item,
        "data_protection": item,
        "audit_logging": item,
        "privacy": item,
        "secrets_management": item,
        "api_security": item,
        "deployment_security": item,
        "testing": item,
    }


def _minimal_output(**overrides) -> dict:
    base = {
        "summary": "Security review summary",
        "review_scope": {
            "project_context_reviewed": True,
            "planning_context_reviewed": True,
            "design_artifact_reviewed": True,
            "notes": [],
        },
        "risk_assessment": {
            "overall_risk": "low",
            "rationale": "No significant risks identified",
            "top_risks": [],
        },
        "findings": [],
        "checklist": _minimal_checklist(),
        "required_before_development": [],
        "recommended_before_deployment": [],
        "security_test_plan": {
            "unit_tests": [],
            "integration_tests": [],
            "authorization_tests": [],
            "negative_tests": [],
            "audit_tests": [],
            "manual_tests": [],
        },
        "open_questions": [],
        "human_review_notes": [],
    }
    base.update(overrides)
    return base


class TestSecurityReviewAgentOutput:
    def test_minimal_valid_output(self):
        data = _minimal_output()
        result = SecurityReviewAgentOutput.model_validate(data)
        assert result.summary == "Security review summary"
        assert result.risk_assessment.overall_risk.value == "low"
        assert len(result.findings) == 0

    def test_empty_summary_rejected(self):
        data = _minimal_output(summary="")
        with pytest.raises(ValidationError):
            SecurityReviewAgentOutput.model_validate(data)

    def test_invalid_finding_category_rejected(self):
        data = _minimal_output()
        data["findings"] = [{
            "id": "SEC-001",
            "title": "Test",
            "category": "invalid_category",
            "severity": "high",
            "affected_area": "API",
            "evidence": "Found issue",
            "risk": "Risk desc",
            "recommendation": "Fix it",
        }]
        with pytest.raises(ValidationError):
            SecurityReviewAgentOutput.model_validate(data)

    def test_invalid_finding_severity_rejected(self):
        data = _minimal_output()
        data["findings"] = [{
            "id": "SEC-001",
            "title": "Test",
            "category": "authentication",
            "severity": "extreme",
            "affected_area": "API",
            "evidence": "Found issue",
            "risk": "Risk desc",
            "recommendation": "Fix it",
        }]
        with pytest.raises(ValidationError):
            SecurityReviewAgentOutput.model_validate(data)

    def test_invalid_checklist_status_rejected(self):
        data = _minimal_output()
        data["checklist"]["authentication"] = {"status": "maybe", "notes": []}
        with pytest.raises(ValidationError):
            SecurityReviewAgentOutput.model_validate(data)

    def test_invalid_overall_risk_rejected(self):
        data = _minimal_output()
        data["risk_assessment"]["overall_risk"] = "extreme"
        with pytest.raises(ValidationError):
            SecurityReviewAgentOutput.model_validate(data)

    def test_empty_required_strings_in_finding_rejected(self):
        data = _minimal_output()
        data["findings"] = [{
            "id": "SEC-001",
            "title": "",
            "category": "authentication",
            "severity": "high",
            "affected_area": "API",
            "evidence": "Found issue",
            "risk": "Risk desc",
            "recommendation": "Fix it",
        }]
        with pytest.raises(ValidationError):
            SecurityReviewAgentOutput.model_validate(data)

    def test_valid_finding_all_severities(self):
        for sev in ["blocker", "high", "medium", "low", "info"]:
            data = _minimal_output()
            data["findings"] = [{
                "id": "SEC-001",
                "title": "Test Finding",
                "category": "authentication",
                "severity": sev,
                "affected_area": "Auth module",
                "evidence": "Evidence here",
                "risk": "Risk description",
                "recommendation": "Recommendation here",
            }]
            result = SecurityReviewAgentOutput.model_validate(data)
            assert result.findings[0].severity.value == sev

    def test_valid_finding_all_categories(self):
        categories = [
            "authentication", "authorization", "input_validation",
            "data_protection", "audit_logging", "privacy",
            "secrets_management", "api_security", "dependency_security",
            "threat_model", "deployment_security", "observability", "other",
        ]
        for cat in categories:
            data = _minimal_output()
            data["findings"] = [{
                "id": "SEC-001",
                "title": "Test",
                "category": cat,
                "severity": "info",
                "affected_area": "Area",
                "evidence": "Evidence",
                "risk": "Risk",
                "recommendation": "Rec",
            }]
            result = SecurityReviewAgentOutput.model_validate(data)
            assert result.findings[0].category.value == cat

    def test_all_checklist_statuses(self):
        for st in ["pass", "gap", "not_applicable", "needs_human_review"]:
            data = _minimal_output()
            data["checklist"]["authentication"] = {"status": st, "notes": ["note"]}
            result = SecurityReviewAgentOutput.model_validate(data)
            assert result.checklist.authentication.status.value == st

    def test_all_overall_risks(self):
        for risk in ["low", "medium", "high", "critical"]:
            data = _minimal_output()
            data["risk_assessment"]["overall_risk"] = risk
            result = SecurityReviewAgentOutput.model_validate(data)
            assert result.risk_assessment.overall_risk.value == risk

    def test_full_output_with_findings_and_actions(self):
        data = _minimal_output()
        data["findings"] = [{
            "id": "SEC-001",
            "title": "Missing rate limiting",
            "category": "api_security",
            "severity": "medium",
            "affected_area": "Auth endpoints",
            "evidence": "No rate limiting mentioned in design",
            "risk": "Brute force attacks possible",
            "recommendation": "Add rate limiting middleware",
            "security_acceptance_criteria": ["Rate limit applied to auth endpoints"],
            "test_recommendations": ["Test 429 returned after threshold"],
        }]
        data["required_before_development"] = [{
            "title": "Add rate limiting spec",
            "reason": "Prevent brute force",
            "maps_to_finding_id": "SEC-001",
        }]
        data["risk_assessment"]["overall_risk"] = "medium"
        result = SecurityReviewAgentOutput.model_validate(data)
        assert len(result.findings) == 1
        assert len(result.required_before_development) == 1
        assert result.required_before_development[0].maps_to_finding_id == "SEC-001"
