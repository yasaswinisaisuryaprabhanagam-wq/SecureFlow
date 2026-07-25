"""Tests for Deployment Readiness Agent output parser."""

import json

import pytest

from app.agents.deployment_readiness_parser import (
    DeploymentReadinessAgentParseError,
    parse_deployment_readiness_agent_output,
)
from app.agents.deployment_readiness_schemas import DeploymentReadinessAgentOutput


def _valid_output_json() -> str:
    """Return a minimal valid output JSON string."""
    data = {
        "summary": "Deployment readiness summary",
        "deployment_readiness_summary": {
            "status": "ready_for_release_preparation",
            "rationale": "All approved",
        },
        "release_scope": {"target_environment": "staging"},
        "deployment_focus": {},
        "readiness_findings": [],
        "environment_configuration": {},
        "database_and_migration_plan": {},
        "build_and_package_plan": {},
        "validation_plan": {},
        "rollback_plan": {"rollback_strategy": "Revert to previous version"},
        "monitoring_and_operations": {},
        "release_checklist": [],
        "deployment_sequence": [],
        "approval_requirements": {},
        "traceability_matrix": [],
        "required_before_deployment": [],
        "manual_release_manager_notes": [],
        "human_review_notes": [],
        "open_questions": [],
    }
    return json.dumps(data)


def test_parse_valid_json():
    result = parse_deployment_readiness_agent_output(_valid_output_json())
    assert isinstance(result, DeploymentReadinessAgentOutput)
    assert result.summary == "Deployment readiness summary"


def test_parse_json_in_code_fences():
    raw = f"```json\n{_valid_output_json()}\n```"
    result = parse_deployment_readiness_agent_output(raw)
    assert isinstance(result, DeploymentReadinessAgentOutput)


def test_parse_json_with_surrounding_text():
    raw = f"Here is the output:\n{_valid_output_json()}\nEnd of output."
    result = parse_deployment_readiness_agent_output(raw)
    assert isinstance(result, DeploymentReadinessAgentOutput)


def test_parse_empty_string_raises():
    with pytest.raises(DeploymentReadinessAgentParseError):
        parse_deployment_readiness_agent_output("")


def test_parse_invalid_json_raises():
    with pytest.raises(DeploymentReadinessAgentParseError):
        parse_deployment_readiness_agent_output("not json at all")


def test_parse_valid_json_missing_required_field_raises():
    data = {"summary": "test"}  # Missing required fields
    with pytest.raises(DeploymentReadinessAgentParseError):
        parse_deployment_readiness_agent_output(json.dumps(data))


def test_parse_returns_correct_status():
    result = parse_deployment_readiness_agent_output(_valid_output_json())
    assert result.deployment_readiness_summary.status == "ready_for_release_preparation"
