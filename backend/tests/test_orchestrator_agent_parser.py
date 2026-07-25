"""Tests for Orchestrator Agent LLM output parser."""

import json

import pytest

from app.agents.orchestrator_parser import (
    OrchestratorAgentParseError,
    get_fallback_guidance,
    parse_orchestrator_agent_output,
)
from app.agents.orchestrator_schemas import OrchestratorGuidanceOutput


def _valid_json() -> str:
    return json.dumps({
        "human_guidance": {
            "plain_language_status": "Project needs planning.",
            "why_this_is_next": "No artifacts exist yet.",
            "what_not_to_skip": ["Security review"],
            "questions_for_human": [],
        },
        "risk_summary": {
            "overall_risk": "low",
            "risk_drivers": [],
            "risk_reduction_next_steps": [],
        },
        "security_summary": {
            "security_gates_satisfied": [],
            "security_gates_pending": [],
            "security_blockers": [],
            "audit_notes": [],
        },
        "open_questions": [],
    })


def test_parses_clean_json():
    output = parse_orchestrator_agent_output(_valid_json())
    assert isinstance(output, OrchestratorGuidanceOutput)
    assert output.human_guidance.plain_language_status == "Project needs planning."


def test_parses_fenced_json():
    text = f"```json\n{_valid_json()}\n```"
    output = parse_orchestrator_agent_output(text)
    assert isinstance(output, OrchestratorGuidanceOutput)


def test_parses_json_with_surrounding_text():
    text = f"Here is the analysis:\n{_valid_json()}\nEnd of response."
    output = parse_orchestrator_agent_output(text)
    assert isinstance(output, OrchestratorGuidanceOutput)


def test_rejects_empty_input():
    with pytest.raises(OrchestratorAgentParseError):
        parse_orchestrator_agent_output("")


def test_rejects_invalid_json():
    with pytest.raises(OrchestratorAgentParseError):
        parse_orchestrator_agent_output("not json at all")


def test_rejects_invalid_schema():
    with pytest.raises(OrchestratorAgentParseError):
        parse_orchestrator_agent_output('{"wrong_field": true}')


def test_fallback_guidance_is_valid():
    fallback = get_fallback_guidance()
    assert isinstance(fallback, OrchestratorGuidanceOutput)
    assert "unavailable" in fallback.human_guidance.plain_language_status.lower()
