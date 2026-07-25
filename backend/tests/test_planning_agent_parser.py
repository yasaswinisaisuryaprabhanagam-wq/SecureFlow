"""Tests for LLM output parser."""

import json

import pytest

from app.agents.llm_parser import PlanningOutputParseError, parse_planning_agent_output
from app.agents.planning_schemas import PlanningAgentOutput


def _valid_json() -> str:
    """Return valid planning output JSON string."""
    data = {
        "summary": "Test plan",
        "goals": ["Goal 1"],
        "non_goals": [],
        "personas": [{"name": "Dev", "description": "Developer", "primary_needs": ["Code"]}],
        "assumptions": [],
        "risks": [{"risk": "Risk 1", "impact": "low", "mitigation": "Handle it"}],
        "security_considerations": {
            "sensitive_data": ["creds"],
            "roles": ["user"],
            "authorization_boundaries": ["project"],
            "abuse_cases": ["sqli"],
            "audit_requirements": ["log ops"],
            "privacy_concerns": ["pii"],
            "security_acceptance_criteria": ["auth"],
        },
        "epics": [{
            "title": "Epic 1",
            "description": "Desc",
            "stories": [{
                "title": "Story 1",
                "user_story": "As a user, I want X, so that Y",
                "acceptance_criteria": ["AC"],
                "security_requirements": [{"category": "authentication", "requirement": "JWT"}],
                "suggested_tasks": ["T1"],
            }],
        }],
        "open_questions": [],
        "design_handoff": {
            "context": "Context",
            "important_decisions_needed": [],
            "suggested_architecture_topics": [],
            "data_model_notes": [],
            "api_notes": [],
            "security_design_focus": [],
        },
    }
    return json.dumps(data)


def test_parses_clean_json():
    result = parse_planning_agent_output(_valid_json())
    assert isinstance(result, PlanningAgentOutput)
    assert result.summary == "Test plan"


def test_parses_fenced_json():
    fenced = f"```json\n{_valid_json()}\n```"
    result = parse_planning_agent_output(fenced)
    assert result.summary == "Test plan"


def test_parses_fenced_without_language_tag():
    fenced = f"```\n{_valid_json()}\n```"
    result = parse_planning_agent_output(fenced)
    assert result.summary == "Test plan"


def test_parses_json_with_surrounding_text():
    text = f"Here is the plan:\n{_valid_json()}\nEnd of plan."
    result = parse_planning_agent_output(text)
    assert result.summary == "Test plan"


def test_rejects_empty_input():
    with pytest.raises(PlanningOutputParseError, match="Empty"):
        parse_planning_agent_output("")


def test_rejects_whitespace_only():
    with pytest.raises(PlanningOutputParseError):
        parse_planning_agent_output("   \n  ")


def test_rejects_invalid_json():
    with pytest.raises(PlanningOutputParseError):
        parse_planning_agent_output("not json at all {{{")


def test_rejects_schema_invalid_json():
    invalid = json.dumps({"summary": "", "goals": []})
    with pytest.raises(PlanningOutputParseError, match="validation failed"):
        parse_planning_agent_output(invalid)


def test_rejects_valid_json_wrong_schema():
    wrong = json.dumps({"foo": "bar", "baz": 123})
    with pytest.raises(PlanningOutputParseError):
        parse_planning_agent_output(wrong)
