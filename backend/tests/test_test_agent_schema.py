"""Tests for Test Agent schema validation."""

import pytest
from pydantic import ValidationError

from app.agents.test_agent_schemas import (
    CoverageFocus,
    ManualSmokeTest,
    RecommendedCommand,
    SuggestedTestFile,
    TestAgentOutput,
    TestCase,
    TestReadinessSummary,
    TestScope,
    TestSuite,
    TraceabilityEntry,
)


def _minimal_output() -> dict:
    """Return a minimal valid TestAgentOutput dict."""
    return {
        "summary": "Minimal test plan output.",
        "test_readiness_summary": {
            "status": "ready_for_test_authoring",
            "rationale": "All inputs are verified.",
            "required_inputs_verified": [],
            "warnings": [],
            "blockers": [],
        },
        "scope": {
            "in_scope": [],
            "out_of_scope": [],
            "assumptions": [],
            "limitations": [],
        },
        "coverage_focus": {
            "changed_files": [],
            "backend_focus": [],
            "frontend_focus": [],
            "api_focus": [],
            "database_focus": [],
            "security_focus": [],
            "audit_focus": [],
            "accessibility_focus": [],
            "not_covered_by_this_plan": [],
        },
        "test_suites": [],
        "authorization_test_plan": {
            "ownership_tests": [],
            "missing_token_tests": [],
            "invalid_token_tests": [],
            "cross_user_access_tests": [],
            "role_boundary_tests": [],
        },
        "negative_test_plan": {
            "invalid_input_tests": [],
            "missing_required_field_tests": [],
            "invalid_enum_tests": [],
            "oversized_payload_tests": [],
            "invalid_state_transition_tests": [],
        },
        "audit_test_plan": {
            "actions_that_must_emit_audit_logs": [],
            "metadata_safety_checks": [],
            "cross_user_audit_visibility_tests": [],
        },
        "frontend_test_plan": {
            "build_checks": [],
            "component_tests": [],
            "form_validation_tests": [],
            "routing_tests": [],
            "accessibility_checks": [],
            "manual_ui_checks": [],
        },
        "suggested_test_files": [],
        "recommended_commands": [],
        "traceability_matrix": [],
        "required_before_validation": [],
        "manual_smoke_tests": [],
        "human_review_notes": [],
        "open_questions": [],
    }


def test_minimal_valid_output():
    output = TestAgentOutput.model_validate(_minimal_output())
    assert output.summary == "Minimal test plan output."
    assert output.test_readiness_summary.status.value == "ready_for_test_authoring"


def test_summary_required():
    data = _minimal_output()
    data["summary"] = ""
    with pytest.raises(ValidationError):
        TestAgentOutput.model_validate(data)


def test_readiness_status_must_be_valid_enum():
    data = _minimal_output()
    data["test_readiness_summary"]["status"] = "invalid_status"
    with pytest.raises(ValidationError):
        TestAgentOutput.model_validate(data)


def test_readiness_rationale_required():
    data = _minimal_output()
    data["test_readiness_summary"]["rationale"] = ""
    with pytest.raises(ValidationError):
        TestAgentOutput.model_validate(data)


def test_test_suite_with_cases():
    data = _minimal_output()
    data["test_suites"] = [
        {
            "id": "TS-001",
            "name": "Auth Tests",
            "type": "api",
            "priority": "critical",
            "target_area": "backend/app/auth",
            "description": "Tests for auth endpoints.",
            "preconditions": ["Test DB"],
            "test_cases": [
                {
                    "id": "TC-001",
                    "title": "Login success",
                    "scenario": "Valid login",
                    "given": ["User exists"],
                    "when": ["POST /login"],
                    "then": ["200 OK"],
                    "assertions": ["token returned"],
                    "test_data": [],
                    "mocks_or_fixtures": [],
                    "maps_to_acceptance_criteria": ["AC-1"],
                    "maps_to_security_requirement": [],
                    "maps_to_code_review_finding": [],
                }
            ],
        }
    ]
    output = TestAgentOutput.model_validate(data)
    assert len(output.test_suites) == 1
    assert output.test_suites[0].id == "TS-001"
    assert len(output.test_suites[0].test_cases) == 1
    assert output.test_suites[0].test_cases[0].id == "TC-001"


def test_invalid_suite_type_rejected():
    data = _minimal_output()
    data["test_suites"] = [
        {
            "id": "TS-X",
            "name": "Bad type",
            "type": "invalid_type",
            "priority": "high",
            "target_area": "backend",
            "description": "Test.",
            "preconditions": [],
            "test_cases": [],
        }
    ]
    with pytest.raises(ValidationError):
        TestAgentOutput.model_validate(data)


def test_invalid_priority_rejected():
    data = _minimal_output()
    data["test_suites"] = [
        {
            "id": "TS-X",
            "name": "Bad priority",
            "type": "unit",
            "priority": "super_critical",
            "target_area": "backend",
            "description": "Test.",
            "preconditions": [],
            "test_cases": [],
        }
    ]
    with pytest.raises(ValidationError):
        TestAgentOutput.model_validate(data)


def test_suggested_file_validation():
    data = _minimal_output()
    data["suggested_test_files"] = [
        {
            "path": "backend/tests/test_auth.py",
            "change_type": "modify",
            "purpose": "Add tests",
            "related_source_files": ["backend/app/auth/router.py"],
            "risk_level": "medium",
        }
    ]
    output = TestAgentOutput.model_validate(data)
    assert len(output.suggested_test_files) == 1
    assert output.suggested_test_files[0].path == "backend/tests/test_auth.py"


def test_invalid_change_type_rejected():
    data = _minimal_output()
    data["suggested_test_files"] = [
        {
            "path": "x.py",
            "change_type": "delete",
            "purpose": "Remove file",
            "related_source_files": [],
            "risk_level": "low",
        }
    ]
    with pytest.raises(ValidationError):
        TestAgentOutput.model_validate(data)


def test_traceability_entry_validation():
    data = _minimal_output()
    data["traceability_matrix"] = [
        {
            "source": "acceptance_criterion",
            "source_ref": "AC-1: Login works",
            "test_case_ids": ["TC-001"],
            "coverage_status": "planned",
        }
    ]
    output = TestAgentOutput.model_validate(data)
    assert len(output.traceability_matrix) == 1
    assert output.traceability_matrix[0].source.value == "acceptance_criterion"


def test_invalid_traceability_source_rejected():
    data = _minimal_output()
    data["traceability_matrix"] = [
        {
            "source": "random_source",
            "source_ref": "X",
            "test_case_ids": [],
            "coverage_status": "planned",
        }
    ]
    with pytest.raises(ValidationError):
        TestAgentOutput.model_validate(data)


def test_manual_smoke_test_validation():
    data = _minimal_output()
    data["manual_smoke_tests"] = [
        {
            "id": "SM-001",
            "title": "Login flow",
            "steps": ["Open browser", "Enter creds", "Click login"],
            "expected_result": "User sees dashboard.",
        }
    ]
    output = TestAgentOutput.model_validate(data)
    assert len(output.manual_smoke_tests) == 1
    assert output.manual_smoke_tests[0].id == "SM-001"


def test_recommended_command_validation():
    data = _minimal_output()
    data["recommended_commands"] = [
        {
            "command": "pytest -v",
            "purpose": "Run tests",
            "scope": "full",
            "when_to_run": "Before merge",
        }
    ]
    output = TestAgentOutput.model_validate(data)
    assert len(output.recommended_commands) == 1
    assert output.recommended_commands[0].scope.value == "full"


def test_all_readiness_statuses_accepted():
    for status in ["ready_for_test_authoring", "conditional_ready", "blocked", "needs_human_review"]:
        data = _minimal_output()
        data["test_readiness_summary"]["status"] = status
        output = TestAgentOutput.model_validate(data)
        assert output.test_readiness_summary.status.value == status


def test_model_dump_roundtrip():
    """Verify model_dump produces data that can be re-validated."""
    output = TestAgentOutput.model_validate(_minimal_output())
    dumped = output.model_dump()
    reparsed = TestAgentOutput.model_validate(dumped)
    assert reparsed.summary == output.summary
