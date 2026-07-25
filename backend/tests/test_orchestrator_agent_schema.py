"""Tests for Orchestrator Agent output Pydantic schema."""

import pytest
from pydantic import ValidationError

from app.agents.orchestrator_schemas import (
    HumanGuidance,
    OrchestratorGuidanceOutput,
    RiskLevel,
    RiskSummary,
    SecuritySummary,
)


def _valid_output() -> dict:
    return {
        "human_guidance": {
            "plain_language_status": "Project is in planning stage.",
            "why_this_is_next": "No planning draft exists yet.",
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
            "security_gates_pending": ["security_review"],
            "security_blockers": [],
            "audit_notes": [],
        },
        "open_questions": [],
    }


def test_valid_output_passes():
    output = OrchestratorGuidanceOutput.model_validate(_valid_output())
    assert output.human_guidance.plain_language_status == "Project is in planning stage."


def test_missing_human_guidance_fails():
    data = _valid_output()
    del data["human_guidance"]
    with pytest.raises(ValidationError):
        OrchestratorGuidanceOutput.model_validate(data)


def test_missing_risk_summary_fails():
    data = _valid_output()
    del data["risk_summary"]
    with pytest.raises(ValidationError):
        OrchestratorGuidanceOutput.model_validate(data)


def test_missing_security_summary_fails():
    data = _valid_output()
    del data["security_summary"]
    with pytest.raises(ValidationError):
        OrchestratorGuidanceOutput.model_validate(data)


def test_invalid_risk_level_fails():
    data = _valid_output()
    data["risk_summary"]["overall_risk"] = "catastrophic"
    with pytest.raises(ValidationError):
        OrchestratorGuidanceOutput.model_validate(data)


def test_valid_risk_levels():
    for level in ["low", "medium", "high", "critical", "unknown"]:
        data = _valid_output()
        data["risk_summary"]["overall_risk"] = level
        output = OrchestratorGuidanceOutput.model_validate(data)
        assert output.risk_summary.overall_risk == RiskLevel(level)


def test_empty_plain_language_status_fails():
    data = _valid_output()
    data["human_guidance"]["plain_language_status"] = ""
    with pytest.raises(ValidationError):
        OrchestratorGuidanceOutput.model_validate(data)


def test_empty_why_this_is_next_fails():
    data = _valid_output()
    data["human_guidance"]["why_this_is_next"] = ""
    with pytest.raises(ValidationError):
        OrchestratorGuidanceOutput.model_validate(data)


def test_roundtrip_serialization():
    data = _valid_output()
    output = OrchestratorGuidanceOutput.model_validate(data)
    serialized = output.model_dump()
    output2 = OrchestratorGuidanceOutput.model_validate(serialized)
    assert output2.human_guidance.plain_language_status == output.human_guidance.plain_language_status
