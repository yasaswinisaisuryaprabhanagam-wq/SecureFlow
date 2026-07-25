"""Tests for the Design Agent output parser."""

import json

import pytest

from app.agents.design_parser import DesignOutputParseError, parse_design_agent_output
from app.agents.design_schemas import DesignAgentOutput


def _build_valid_json() -> str:
    """Return a valid DesignAgentOutput as JSON string."""
    data = {
        "summary": "Test design",
        "architecture_overview": {
            "style": "monolith",
            "description": "Simple monolith",
            "key_decisions": [],
            "tradeoffs": [],
        },
        "components": [
            {"name": "API", "layer": "backend", "responsibility": "Handle requests"}
        ],
        "api_contracts": [],
        "data_model": {"entities": [], "migration_notes": []},
        "security_design": {
            "authentication": [],
            "authorization": [],
            "input_validation": [],
            "data_protection": [],
            "audit_logging": [],
            "secrets_management": [],
            "privacy": [],
        },
        "threat_model": {
            "assets": [],
            "trust_boundaries": [],
            "threats": [],
            "security_assumptions": [],
        },
        "implementation_plan": [
            {"step": 1, "title": "Step 1", "description": "Do it"}
        ],
        "testing_strategy": {
            "unit_tests": [],
            "integration_tests": [],
            "security_tests": [],
            "accessibility_tests": [],
            "manual_tests": [],
        },
        "deployment_notes": {
            "configuration": [],
            "database_migrations": [],
            "feature_flags": [],
            "rollback_plan": [],
            "monitoring": [],
        },
        "open_questions": [],
        "development_handoff": {
            "recommended_first_task": "Create model",
            "files_likely_to_change": [],
            "sequence": [],
            "definition_of_done": [],
        },
    }
    return json.dumps(data)


class TestDesignParser:
    def test_parse_valid_json(self):
        raw = _build_valid_json()
        result = parse_design_agent_output(raw)
        assert isinstance(result, DesignAgentOutput)
        assert result.summary == "Test design"

    def test_parse_json_in_code_fences(self):
        raw = "```json\n" + _build_valid_json() + "\n```"
        result = parse_design_agent_output(raw)
        assert isinstance(result, DesignAgentOutput)

    def test_parse_json_with_surrounding_text(self):
        raw = "Here is the design:\n" + _build_valid_json() + "\nThank you."
        result = parse_design_agent_output(raw)
        assert isinstance(result, DesignAgentOutput)

    def test_parse_empty_string_raises(self):
        with pytest.raises(DesignOutputParseError, match="Empty"):
            parse_design_agent_output("")

    def test_parse_whitespace_only_raises(self):
        with pytest.raises(DesignOutputParseError, match="Empty"):
            parse_design_agent_output("   \n  ")

    def test_parse_invalid_json_raises(self):
        with pytest.raises(DesignOutputParseError):
            parse_design_agent_output("this is not json at all")

    def test_parse_valid_json_but_wrong_schema_raises(self):
        with pytest.raises(DesignOutputParseError, match="Schema validation"):
            parse_design_agent_output('{"not_a_valid_field": true}')

    def test_parse_missing_required_field_raises(self):
        data = json.loads(_build_valid_json())
        del data["summary"]
        with pytest.raises(DesignOutputParseError, match="Schema validation"):
            parse_design_agent_output(json.dumps(data))

    def test_parse_json_with_extra_fields_accepted(self):
        data = json.loads(_build_valid_json())
        data["extra_field"] = "ignored"
        result = parse_design_agent_output(json.dumps(data))
        assert isinstance(result, DesignAgentOutput)
