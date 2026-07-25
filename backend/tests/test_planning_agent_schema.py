"""Tests for Planning Agent Pydantic output schema validation."""

import pytest
from pydantic import ValidationError

from app.agents.planning_schemas import (
    Epic,
    PlanningAgentOutput,
    Risk,
    SecurityConsiderations,
    Story,
    StorySecurityRequirement,
    DesignHandoff,
    Persona,
)


def _valid_output_data() -> dict:
    """Return a minimal valid planning output dict."""
    return {
        "summary": "A valid plan summary",
        "goals": ["Goal one"],
        "non_goals": [],
        "personas": [
            {"name": "User", "description": "Primary user", "primary_needs": ["Need"]}
        ],
        "assumptions": [],
        "risks": [
            {"risk": "A risk", "impact": "medium", "mitigation": "Mitigate it"}
        ],
        "security_considerations": {
            "sensitive_data": ["passwords"],
            "roles": ["admin"],
            "authorization_boundaries": ["project scope"],
            "abuse_cases": ["injection"],
            "audit_requirements": ["log changes"],
            "privacy_concerns": ["PII"],
            "security_acceptance_criteria": ["auth required"],
        },
        "epics": [
            {
                "title": "Epic 1",
                "description": "First epic",
                "stories": [
                    {
                        "title": "Story 1",
                        "user_story": "As a user, I want X, so that Y",
                        "acceptance_criteria": ["AC1"],
                        "security_requirements": [
                            {"category": "authentication", "requirement": "Require JWT"}
                        ],
                        "suggested_tasks": ["Task 1"],
                    }
                ],
            }
        ],
        "open_questions": ["Q1"],
        "design_handoff": {
            "context": "Design context",
            "important_decisions_needed": ["Decision 1"],
            "suggested_architecture_topics": ["Topic 1"],
            "data_model_notes": ["Note 1"],
            "api_notes": ["API note"],
            "security_design_focus": ["Focus 1"],
        },
    }


def test_valid_output_passes_validation():
    data = _valid_output_data()
    output = PlanningAgentOutput.model_validate(data)
    assert output.summary == "A valid plan summary"
    assert len(output.goals) == 1
    assert len(output.epics) == 1


def test_missing_summary_fails():
    data = _valid_output_data()
    del data["summary"]
    with pytest.raises(ValidationError):
        PlanningAgentOutput.model_validate(data)


def test_empty_summary_fails():
    data = _valid_output_data()
    data["summary"] = ""
    with pytest.raises(ValidationError):
        PlanningAgentOutput.model_validate(data)


def test_missing_goals_fails():
    data = _valid_output_data()
    del data["goals"]
    with pytest.raises(ValidationError):
        PlanningAgentOutput.model_validate(data)


def test_empty_goals_list_fails():
    data = _valid_output_data()
    data["goals"] = []
    with pytest.raises(ValidationError):
        PlanningAgentOutput.model_validate(data)


def test_missing_epics_fails():
    data = _valid_output_data()
    del data["epics"]
    with pytest.raises(ValidationError):
        PlanningAgentOutput.model_validate(data)


def test_empty_epics_list_fails():
    data = _valid_output_data()
    data["epics"] = []
    with pytest.raises(ValidationError):
        PlanningAgentOutput.model_validate(data)


def test_missing_personas_fails():
    data = _valid_output_data()
    del data["personas"]
    with pytest.raises(ValidationError):
        PlanningAgentOutput.model_validate(data)


def test_invalid_risk_impact_fails():
    data = _valid_output_data()
    data["risks"] = [{"risk": "A risk", "impact": "extreme", "mitigation": "fix it"}]
    with pytest.raises(ValidationError):
        PlanningAgentOutput.model_validate(data)


def test_invalid_security_category_fails():
    data = _valid_output_data()
    data["epics"][0]["stories"][0]["security_requirements"] = [
        {"category": "invalid_category", "requirement": "something"}
    ]
    with pytest.raises(ValidationError):
        PlanningAgentOutput.model_validate(data)


def test_empty_risk_text_fails():
    data = _valid_output_data()
    data["risks"] = [{"risk": "", "impact": "low", "mitigation": "fix"}]
    with pytest.raises(ValidationError):
        PlanningAgentOutput.model_validate(data)


def test_empty_persona_name_fails():
    data = _valid_output_data()
    data["personas"] = [{"name": "", "description": "Desc", "primary_needs": []}]
    with pytest.raises(ValidationError):
        PlanningAgentOutput.model_validate(data)


def test_all_valid_risk_impacts():
    for impact in ["low", "medium", "high", "critical"]:
        risk = Risk(risk="A risk", impact=impact, mitigation="Fix")
        assert risk.impact == impact


def test_all_valid_security_categories():
    categories = [
        "authentication", "authorization", "input_validation",
        "data_protection", "audit_logging", "privacy",
        "secrets", "dependency_security", "other",
    ]
    for cat in categories:
        sr = StorySecurityRequirement(category=cat, requirement="Req")
        assert sr.category == cat
