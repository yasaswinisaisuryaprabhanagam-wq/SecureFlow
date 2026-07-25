"""Tests for Security Test Agent output parser."""

import json

import pytest

from app.agents.security_test_parser import (
    SecurityTestAgentParseError,
    parse_security_test_agent_output,
)
from app.agents.security_test_schemas import SecurityTestAgentOutput


def _valid_output_json() -> str:
    """Return a minimal valid output JSON string."""
    data = {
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
    return json.dumps(data)


def test_parse_valid_json():
    result = parse_security_test_agent_output(_valid_output_json())
    assert isinstance(result, SecurityTestAgentOutput)
    assert result.summary == "Security test plan summary"


def test_parse_json_in_code_fences():
    raw = f"```json\n{_valid_output_json()}\n```"
    result = parse_security_test_agent_output(raw)
    assert isinstance(result, SecurityTestAgentOutput)


def test_parse_json_with_surrounding_text():
    raw = f"Here is the output:\n{_valid_output_json()}\nDone."
    result = parse_security_test_agent_output(raw)
    assert isinstance(result, SecurityTestAgentOutput)


def test_parse_empty_raises():
    with pytest.raises(SecurityTestAgentParseError, match="Empty"):
        parse_security_test_agent_output("")


def test_parse_whitespace_raises():
    with pytest.raises(SecurityTestAgentParseError):
        parse_security_test_agent_output("   \n  ")


def test_parse_invalid_json_raises():
    with pytest.raises(SecurityTestAgentParseError):
        parse_security_test_agent_output("not json at all {{{")


def test_parse_valid_json_wrong_schema_raises():
    with pytest.raises(SecurityTestAgentParseError, match="Schema validation"):
        parse_security_test_agent_output('{"foo": "bar"}')


def test_parse_preserves_all_fields():
    raw = _valid_output_json()
    result = parse_security_test_agent_output(raw)
    assert result.security_test_readiness_summary.status.value == "ready_for_security_test_authoring"
    assert result.gap_findings == []
    assert result.abuse_cases == []
