"""Tests for Test Agent parser."""

import json

import pytest

from app.agents.test_agent_parser import TestAgentParseError, parse_test_agent_output
from app.agents.test_agent_schemas import TestAgentOutput


def _valid_output_json() -> str:
    """Return a valid JSON string of TestAgentOutput."""
    from app.agents.test_agent_schemas import (
        AuthorizationTestPlan,
        AuditTestPlan,
        CoverageFocus,
        FrontendTestPlan,
        NegativeTestPlan,
        TestReadinessSummary,
        TestScope,
    )

    output = TestAgentOutput(
        summary="Test plan for auth module.",
        test_readiness_summary=TestReadinessSummary(
            status="ready_for_test_authoring",
            rationale="All prerequisites met.",
            required_inputs_verified=["code_review_approved"],
            warnings=[],
            blockers=[],
        ),
        scope=TestScope(
            in_scope=["Auth endpoints"],
            out_of_scope=[],
            assumptions=[],
            limitations=[],
        ),
        coverage_focus=CoverageFocus(
            changed_files=["backend/app/auth/router.py"],
            backend_focus=["Auth logic"],
            frontend_focus=[],
            api_focus=[],
            database_focus=[],
            security_focus=[],
            audit_focus=[],
            accessibility_focus=[],
            not_covered_by_this_plan=[],
        ),
        test_suites=[],
        authorization_test_plan=AuthorizationTestPlan(
            ownership_tests=[],
            missing_token_tests=[],
            invalid_token_tests=[],
            cross_user_access_tests=[],
            role_boundary_tests=[],
        ),
        negative_test_plan=NegativeTestPlan(
            invalid_input_tests=[],
            missing_required_field_tests=[],
            invalid_enum_tests=[],
            oversized_payload_tests=[],
            invalid_state_transition_tests=[],
        ),
        audit_test_plan=AuditTestPlan(
            actions_that_must_emit_audit_logs=[],
            metadata_safety_checks=[],
            cross_user_audit_visibility_tests=[],
        ),
        frontend_test_plan=FrontendTestPlan(
            build_checks=[],
            component_tests=[],
            form_validation_tests=[],
            routing_tests=[],
            accessibility_checks=[],
            manual_ui_checks=[],
        ),
        suggested_test_files=[],
        recommended_commands=[],
        traceability_matrix=[],
        required_before_validation=[],
        manual_smoke_tests=[],
        human_review_notes=[],
        open_questions=[],
    )
    return output.model_dump_json()


def test_parse_valid_json():
    raw = _valid_output_json()
    result = parse_test_agent_output(raw)
    assert result.summary == "Test plan for auth module."
    assert result.test_readiness_summary.status.value == "ready_for_test_authoring"


def test_parse_json_in_code_fences():
    raw = f"```json\n{_valid_output_json()}\n```"
    result = parse_test_agent_output(raw)
    assert result.summary == "Test plan for auth module."


def test_parse_json_with_surrounding_text():
    raw = f"Here is the test plan:\n{_valid_output_json()}\nEnd of output."
    result = parse_test_agent_output(raw)
    assert result.summary == "Test plan for auth module."


def test_parse_empty_raises():
    with pytest.raises(TestAgentParseError, match="Empty LLM response"):
        parse_test_agent_output("")


def test_parse_whitespace_raises():
    with pytest.raises(TestAgentParseError, match="Empty LLM response"):
        parse_test_agent_output("   \n\t  ")


def test_parse_invalid_json_raises():
    with pytest.raises(TestAgentParseError):
        parse_test_agent_output("not json at all")


def test_parse_valid_json_wrong_schema_raises():
    raw = json.dumps({"summary": "ok", "wrong_field": True})
    with pytest.raises(TestAgentParseError, match="Schema validation failed"):
        parse_test_agent_output(raw)


def test_parse_preserves_all_fields():
    raw = _valid_output_json()
    result = parse_test_agent_output(raw)
    assert result.scope.in_scope == ["Auth endpoints"]
    assert result.coverage_focus.changed_files == ["backend/app/auth/router.py"]
