"""Tests for the Development Agent output parser."""

import json

import pytest

from app.agents.development_parser import DevelopmentParseError, parse_development_agent_output
from app.agents.development_schemas import DevelopmentAgentOutput


def _build_valid_json() -> str:
    data = {
        "summary": "Test development plan",
        "readiness_summary": {
            "status": "ready",
            "rationale": "All prerequisites met",
            "required_inputs_verified": [],
            "warnings": [],
            "blockers": [],
        },
        "implementation_scope": {
            "in_scope": [], "out_of_scope": [],
            "assumptions": [], "constraints": [],
        },
        "work_breakdown": [],
        "file_change_plan": [],
        "backend_plan": {
            "models": [], "schemas": [], "services": [],
            "routers": [], "dependencies": [], "error_handling": [],
        },
        "frontend_plan": {
            "pages": [], "components": [], "api_clients": [],
            "routing": [], "state_management": [], "accessibility_notes": [],
        },
        "api_plan": [],
        "database_plan": {
            "new_tables": [], "changed_tables": [], "relationships": [],
            "indexes": [], "migration_notes": [], "rollback_notes": [],
        },
        "security_implementation_plan": {
            "authentication": [], "authorization": [], "input_validation": [],
            "data_protection": [], "audit_logging": [], "secrets_management": [],
            "privacy": [], "security_review_findings_to_address": [],
        },
        "test_plan": {
            "unit_tests": [], "api_tests": [], "integration_tests": [],
            "authorization_tests": [], "negative_tests": [], "audit_tests": [],
            "frontend_build_checks": [], "manual_smoke_tests": [],
        },
        "implementation_sequence": [],
        "review_checklist": [],
        "definition_of_done": [],
        "open_questions": [],
        "human_review_notes": [],
    }
    return json.dumps(data)


class TestDevelopmentParser:
    def test_parse_valid_json(self):
        raw = _build_valid_json()
        result = parse_development_agent_output(raw)
        assert isinstance(result, DevelopmentAgentOutput)
        assert result.summary == "Test development plan"

    def test_parse_json_in_code_fences(self):
        raw = "```json\n" + _build_valid_json() + "\n```"
        result = parse_development_agent_output(raw)
        assert isinstance(result, DevelopmentAgentOutput)

    def test_parse_json_with_surrounding_text(self):
        raw = "Here is the plan:\n" + _build_valid_json() + "\nDone."
        result = parse_development_agent_output(raw)
        assert isinstance(result, DevelopmentAgentOutput)

    def test_parse_empty_string_raises(self):
        with pytest.raises(DevelopmentParseError, match="Empty"):
            parse_development_agent_output("")

    def test_parse_whitespace_only_raises(self):
        with pytest.raises(DevelopmentParseError, match="Empty"):
            parse_development_agent_output("   \n  ")

    def test_parse_invalid_json_raises(self):
        with pytest.raises(DevelopmentParseError):
            parse_development_agent_output("not json at all")

    def test_parse_valid_json_wrong_schema_raises(self):
        with pytest.raises(DevelopmentParseError, match="Schema validation"):
            parse_development_agent_output('{"not_valid": true}')

    def test_parse_missing_required_field_raises(self):
        data = json.loads(_build_valid_json())
        del data["summary"]
        with pytest.raises(DevelopmentParseError, match="Schema validation"):
            parse_development_agent_output(json.dumps(data))

    def test_parse_extra_fields_accepted(self):
        data = json.loads(_build_valid_json())
        data["extra_field"] = "ignored"
        result = parse_development_agent_output(json.dumps(data))
        assert isinstance(result, DevelopmentAgentOutput)
