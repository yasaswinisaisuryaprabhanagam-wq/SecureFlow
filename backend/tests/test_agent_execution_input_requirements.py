"""Tests for input requirements logic."""

import pytest

from app.agent_execution.input_requirements import get_input_requirements, is_action_executable


def test_planning_requires_title_and_idea():
    reqs = get_input_requirements("generate_planning_draft")
    assert reqs is not None
    names = [f.name for f in reqs.stored_inputs]
    assert "title" in names
    assert "idea" in names


def test_design_requires_title():
    reqs = get_input_requirements("generate_design_artifact")
    names = [f.name for f in reqs.stored_inputs]
    assert "title" in names
    assert len(reqs.runtime_inputs) == 0


def test_security_review_requires_title():
    reqs = get_input_requirements("generate_security_review")
    names = [f.name for f in reqs.stored_inputs]
    assert "title" in names


def test_development_plan_requires_title():
    reqs = get_input_requirements("generate_development_plan")
    names = [f.name for f in reqs.stored_inputs]
    assert "title" in names


def test_code_review_requires_title_and_runtime_diff():
    reqs = get_input_requirements("generate_code_review")
    stored_names = [f.name for f in reqs.stored_inputs]
    runtime_names = [f.name for f in reqs.runtime_inputs]
    assert "title" in stored_names
    assert "diff_text" in runtime_names


def test_test_plan_requires_title_and_runtime_diff():
    reqs = get_input_requirements("generate_test_plan")
    runtime_names = [f.name for f in reqs.runtime_inputs]
    assert "diff_text" in runtime_names


def test_security_test_plan_requires_title_and_runtime_diff():
    reqs = get_input_requirements("generate_security_test_plan")
    runtime_names = [f.name for f in reqs.runtime_inputs]
    assert "diff_text" in runtime_names


def test_deployment_readiness_requires_title_env_and_runtime_diff():
    reqs = get_input_requirements("generate_deployment_readiness")
    stored_names = [f.name for f in reqs.stored_inputs]
    assert "title" in stored_names
    assert "target_environment" in stored_names
    assert "release_notes" in stored_names
    runtime_names = [f.name for f in reqs.runtime_inputs]
    assert "diff_text" in runtime_names


def test_invalid_target_environment_options():
    reqs = get_input_requirements("generate_deployment_readiness")
    env_field = next(f for f in reqs.stored_inputs if f.name == "target_environment")
    assert "local" in env_field.options
    assert "production" in env_field.options
    assert "nonexistent" not in env_field.options


def test_oversized_input_max_length():
    reqs = get_input_requirements("generate_planning_draft")
    title_field = next(f for f in reqs.stored_inputs if f.name == "title")
    assert title_field.max_length == 300
