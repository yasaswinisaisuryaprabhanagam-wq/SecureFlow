"""Tests for Security Test Agent output schema validation."""

import pytest
from pydantic import ValidationError

from app.agents.security_test_schemas import (
    AbuseCase,
    ApiSecurityTestPlan,
    AuditLoggingTestPlan,
    AuthenticationTestPlan,
    AuthorizationTestPlan,
    DataProtectionTestPlan,
    DependencySecurityTestPlan,
    DeploymentSecurityChecks,
    GapFinding,
    InputValidationTestPlan,
    ManualSecurityValidation,
    PrivacyTestPlan,
    RecommendedSecurityCommand,
    SecretsAndConfigTestPlan,
    SecurityFocus,
    SecurityTestAgentOutput,
    SecurityTestCase,
    SecurityTestReadinessSummary,
    SecurityTestScope,
    SecurityTestSuite,
    SecurityTraceabilityEntry,
    SuggestedSecurityTestFile,
)


def _minimal_output() -> dict:
    """Return minimal valid SecurityTestAgentOutput dict."""
    return {
        "summary": "Security test plan summary",
        "security_test_readiness_summary": {
            "status": "ready_for_security_test_authoring",
            "rationale": "All approved",
        },
        "scope": {},
        "security_focus": {},
        "gap_findings": [],
        "security_test_suites": [],
        "authentication_test_plan": {},
        "authorization_test_plan": {},
        "input_validation_test_plan": {},
        "data_protection_test_plan": {},
        "audit_logging_test_plan": {},
        "secrets_and_config_test_plan": {},
        "dependency_security_test_plan": {},
        "api_security_test_plan": {},
        "privacy_test_plan": {},
        "deployment_security_checks": {},
        "abuse_cases": [],
        "suggested_security_test_files": [],
        "recommended_security_commands": [],
        "traceability_matrix": [],
        "required_before_security_validation": [],
        "manual_security_validation": [],
        "human_review_notes": [],
        "open_questions": [],
    }


def test_minimal_valid_output():
    data = _minimal_output()
    output = SecurityTestAgentOutput.model_validate(data)
    assert output.summary == "Security test plan summary"


def test_summary_required():
    data = _minimal_output()
    data["summary"] = ""
    with pytest.raises(ValidationError):
        SecurityTestAgentOutput.model_validate(data)


def test_invalid_readiness_status():
    data = _minimal_output()
    data["security_test_readiness_summary"]["status"] = "invalid_status"
    with pytest.raises(ValidationError):
        SecurityTestAgentOutput.model_validate(data)


def test_invalid_gap_category():
    data = _minimal_output()
    data["gap_findings"] = [{
        "id": "STG-001",
        "title": "Test gap",
        "category": "invalid_category",
        "severity": "high",
        "evidence": "test",
        "risk": "test",
        "recommendation": "test",
    }]
    with pytest.raises(ValidationError):
        SecurityTestAgentOutput.model_validate(data)


def test_invalid_gap_severity():
    data = _minimal_output()
    data["gap_findings"] = [{
        "id": "STG-001",
        "title": "Test gap",
        "category": "authentication",
        "severity": "invalid_severity",
        "evidence": "test",
        "risk": "test",
        "recommendation": "test",
    }]
    with pytest.raises(ValidationError):
        SecurityTestAgentOutput.model_validate(data)


def test_invalid_suite_type():
    data = _minimal_output()
    data["security_test_suites"] = [{
        "id": "SEC-TEST-001",
        "name": "Test Suite",
        "type": "invalid_type",
        "priority": "high",
        "target_area": "backend",
        "description": "Test",
    }]
    with pytest.raises(ValidationError):
        SecurityTestAgentOutput.model_validate(data)


def test_invalid_priority():
    data = _minimal_output()
    data["security_test_suites"] = [{
        "id": "SEC-TEST-001",
        "name": "Test Suite",
        "type": "authentication",
        "priority": "invalid_priority",
        "target_area": "backend",
        "description": "Test",
    }]
    with pytest.raises(ValidationError):
        SecurityTestAgentOutput.model_validate(data)


def test_invalid_suggested_file_change_type():
    data = _minimal_output()
    data["suggested_security_test_files"] = [{
        "path": "test.py",
        "change_type": "invalid",
        "purpose": "testing",
        "risk_level": "low",
    }]
    with pytest.raises(ValidationError):
        SecurityTestAgentOutput.model_validate(data)


def test_invalid_risk_level():
    data = _minimal_output()
    data["suggested_security_test_files"] = [{
        "path": "test.py",
        "change_type": "create",
        "purpose": "testing",
        "risk_level": "invalid",
    }]
    with pytest.raises(ValidationError):
        SecurityTestAgentOutput.model_validate(data)


def test_invalid_command_scope():
    data = _minimal_output()
    data["recommended_security_commands"] = [{
        "command": "pytest",
        "purpose": "testing",
        "scope": "invalid",
        "when_to_run": "now",
    }]
    with pytest.raises(ValidationError):
        SecurityTestAgentOutput.model_validate(data)


def test_invalid_traceability_source():
    data = _minimal_output()
    data["traceability_matrix"] = [{
        "source": "invalid_source",
        "source_ref": "test",
        "security_test_case_ids": [],
        "coverage_status": "planned",
    }]
    with pytest.raises(ValidationError):
        SecurityTestAgentOutput.model_validate(data)


def test_invalid_coverage_status():
    data = _minimal_output()
    data["traceability_matrix"] = [{
        "source": "security_requirement",
        "source_ref": "test",
        "security_test_case_ids": [],
        "coverage_status": "invalid",
    }]
    with pytest.raises(ValidationError):
        SecurityTestAgentOutput.model_validate(data)


def test_valid_gap_finding():
    data = _minimal_output()
    data["gap_findings"] = [{
        "id": "STG-001",
        "title": "Missing input validation",
        "category": "input_validation",
        "severity": "medium",
        "evidence": "No max length on title",
        "risk": "DoS via oversized input",
        "recommendation": "Add max_length constraint",
        "required_before_security_validation": True,
    }]
    output = SecurityTestAgentOutput.model_validate(data)
    assert len(output.gap_findings) == 1
    assert output.gap_findings[0].required_before_security_validation is True


def test_model_dump_roundtrip():
    data = _minimal_output()
    output = SecurityTestAgentOutput.model_validate(data)
    dumped = output.model_dump()
    restored = SecurityTestAgentOutput.model_validate(dumped)
    assert restored.summary == output.summary


def test_all_readiness_statuses_accepted():
    for status in ["ready_for_security_test_authoring", "conditional_ready", "blocked", "needs_human_review"]:
        data = _minimal_output()
        data["security_test_readiness_summary"]["status"] = status
        output = SecurityTestAgentOutput.model_validate(data)
        assert output.security_test_readiness_summary.status.value == status
