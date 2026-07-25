"""Tests for the Security Review Agent output parser."""

import json

import pytest

from app.agents.security_review_parser import SecurityReviewParseError, parse_security_review_agent_output
from app.agents.security_review_schemas import SecurityReviewAgentOutput


def _build_valid_json() -> str:
    item = {"status": "pass", "notes": []}
    data = {
        "summary": "Test security review",
        "review_scope": {
            "project_context_reviewed": True,
            "planning_context_reviewed": True,
            "design_artifact_reviewed": True,
            "notes": [],
        },
        "risk_assessment": {
            "overall_risk": "low",
            "rationale": "No significant issues",
            "top_risks": [],
        },
        "findings": [],
        "checklist": {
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
        },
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
    return json.dumps(data)


class TestSecurityReviewParser:
    def test_parse_valid_json(self):
        raw = _build_valid_json()
        result = parse_security_review_agent_output(raw)
        assert isinstance(result, SecurityReviewAgentOutput)
        assert result.summary == "Test security review"

    def test_parse_json_in_code_fences(self):
        raw = "```json\n" + _build_valid_json() + "\n```"
        result = parse_security_review_agent_output(raw)
        assert isinstance(result, SecurityReviewAgentOutput)

    def test_parse_json_with_surrounding_text(self):
        raw = "Here is the review:\n" + _build_valid_json() + "\nDone."
        result = parse_security_review_agent_output(raw)
        assert isinstance(result, SecurityReviewAgentOutput)

    def test_parse_empty_string_raises(self):
        with pytest.raises(SecurityReviewParseError, match="Empty"):
            parse_security_review_agent_output("")

    def test_parse_whitespace_only_raises(self):
        with pytest.raises(SecurityReviewParseError, match="Empty"):
            parse_security_review_agent_output("   \n  ")

    def test_parse_invalid_json_raises(self):
        with pytest.raises(SecurityReviewParseError):
            parse_security_review_agent_output("not json at all")

    def test_parse_valid_json_wrong_schema_raises(self):
        with pytest.raises(SecurityReviewParseError, match="Schema validation"):
            parse_security_review_agent_output('{"not_valid": true}')

    def test_parse_missing_required_field_raises(self):
        data = json.loads(_build_valid_json())
        del data["summary"]
        with pytest.raises(SecurityReviewParseError, match="Schema validation"):
            parse_security_review_agent_output(json.dumps(data))

    def test_parse_extra_fields_accepted(self):
        data = json.loads(_build_valid_json())
        data["extra_field"] = "ignored"
        result = parse_security_review_agent_output(json.dumps(data))
        assert isinstance(result, SecurityReviewAgentOutput)
