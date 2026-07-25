"""Tests for deterministic Security Test Plan Gate evaluation."""

import pytest

from app.agents.security_test_schemas import (
    ApiSecurityTestPlan,
    AuditLoggingTestPlan,
    AuthenticationTestPlan,
    AuthorizationTestPlan,
    DataProtectionTestPlan,
    DependencySecurityTestPlan,
    DeploymentSecurityChecks,
    GapFinding,
    InputValidationTestPlan,
    PrivacyTestPlan,
    SecretsAndConfigTestPlan,
    SecurityFocus,
    SecurityTestAgentOutput,
    SecurityTestReadinessSummary,
    SecurityTestScope,
)
from app.security_test_plans.gate import (
    SecurityTestPlanGateStatus,
    evaluate_security_test_plan_gate,
)


def _minimal_output(**overrides) -> SecurityTestAgentOutput:
    """Create a minimal valid output with optional overrides."""
    kwargs = {
        "summary": "Test plan",
        "security_test_readiness_summary": SecurityTestReadinessSummary(
            status="ready_for_security_test_authoring",
            rationale="All good",
        ),
        "scope": SecurityTestScope(),
        "security_focus": SecurityFocus(),
        "gap_findings": [],
        "security_test_suites": [],
        "authentication_test_plan": AuthenticationTestPlan(),
        "authorization_test_plan": AuthorizationTestPlan(),
        "input_validation_test_plan": InputValidationTestPlan(),
        "data_protection_test_plan": DataProtectionTestPlan(),
        "audit_logging_test_plan": AuditLoggingTestPlan(),
        "secrets_and_config_test_plan": SecretsAndConfigTestPlan(),
        "dependency_security_test_plan": DependencySecurityTestPlan(),
        "api_security_test_plan": ApiSecurityTestPlan(),
        "privacy_test_plan": PrivacyTestPlan(),
        "deployment_security_checks": DeploymentSecurityChecks(),
        "abuse_cases": [],
        "suggested_security_test_files": [],
        "recommended_security_commands": [],
        "traceability_matrix": [],
        "required_before_security_validation": [],
        "manual_security_validation": [],
        "human_review_notes": [],
        "open_questions": [],
    }
    kwargs.update(overrides)
    return SecurityTestAgentOutput(**kwargs)


def test_no_gaps_returns_ready():
    output = _minimal_output()
    result = evaluate_security_test_plan_gate(output)
    assert result.status == SecurityTestPlanGateStatus.ready
    assert result.allows_approval is True


def test_only_low_info_gaps_returns_ready():
    output = _minimal_output(gap_findings=[
        GapFinding(
            id="STG-001", title="Minor", category="other",
            severity="low", evidence="e", risk="r", recommendation="rec",
        ),
        GapFinding(
            id="STG-002", title="Info", category="other",
            severity="info", evidence="e", risk="r", recommendation="rec",
        ),
    ])
    result = evaluate_security_test_plan_gate(output)
    assert result.status == SecurityTestPlanGateStatus.ready


def test_medium_required_gap_returns_changes_requested():
    output = _minimal_output(gap_findings=[
        GapFinding(
            id="STG-001", title="Medium gap", category="authentication",
            severity="medium", evidence="e", risk="r", recommendation="rec",
            required_before_security_validation=True,
        ),
    ])
    result = evaluate_security_test_plan_gate(output)
    assert result.status == SecurityTestPlanGateStatus.changes_requested
    assert result.allows_approval is False


def test_high_required_gap_returns_changes_requested():
    output = _minimal_output(gap_findings=[
        GapFinding(
            id="STG-001", title="High gap", category="authorization",
            severity="high", evidence="e", risk="r", recommendation="rec",
            required_before_security_validation=True,
        ),
    ])
    result = evaluate_security_test_plan_gate(output)
    assert result.status == SecurityTestPlanGateStatus.changes_requested


def test_blocker_gap_returns_blocked():
    output = _minimal_output(gap_findings=[
        GapFinding(
            id="STG-001", title="Blocker gap", category="secrets_management",
            severity="blocker", evidence="e", risk="r", recommendation="rec",
        ),
    ])
    result = evaluate_security_test_plan_gate(output)
    assert result.status == SecurityTestPlanGateStatus.blocked
    assert result.allows_approval is False


def test_human_review_dependency_returns_needs_human_review():
    output = _minimal_output(
        human_review_notes=["This requires human decision needed before proceeding"]
    )
    result = evaluate_security_test_plan_gate(output)
    assert result.status == SecurityTestPlanGateStatus.needs_human_review


def test_blocker_overrides_human_review():
    output = _minimal_output(
        gap_findings=[
            GapFinding(
                id="STG-001", title="Blocker", category="authentication",
                severity="blocker", evidence="e", risk="r", recommendation="rec",
            ),
        ],
        human_review_notes=["Requires human decision needed"],
    )
    result = evaluate_security_test_plan_gate(output)
    assert result.status == SecurityTestPlanGateStatus.blocked
