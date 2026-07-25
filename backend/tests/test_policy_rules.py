"""Tests for deterministic policy rules."""

import pytest
from app.policy_engine.context import PolicyContext
from app.policy_engine.rules import (
    evaluate_policy, evaluate_access_policy,
    evaluate_mutation_policy, evaluate_content_policy,
)


def _ctx(**kwargs) -> PolicyContext:
    defaults = dict(
        project_id="p1", project_owned=True, actor_user_id="u1", owner_id="u1",
        action_name="generate_planning_draft", resource_type="planning_draft",
    )
    defaults.update(kwargs)
    return PolicyContext(**defaults)


def test_owned_project_allowed():
    result = evaluate_policy(_ctx())
    assert result.effect == "allow"
    assert result.decision_code == "allowed"


def test_cross_user_denied():
    result = evaluate_access_policy(_ctx(project_owned=False, actor_user_id="u2"))
    assert result.effect == "deny"
    assert result.decision_code == "ownership_denied"


def test_approved_upstream_allows():
    result = evaluate_policy(_ctx(upstream_approved=True))
    assert result.effect == "allow"


def test_missing_upstream_denies():
    result = evaluate_mutation_policy(_ctx(upstream_approved=False, missing_prerequisites=["approved_design"]))
    assert result.effect == "deny"
    assert result.decision_code == "missing_prerequisite"


def test_stale_request_denies():
    result = evaluate_mutation_policy(_ctx(is_stale=True, stale_reason="State changed"))
    assert result.effect == "deny"
    assert result.decision_code == "stale_request"


def test_secret_payload_needs_review():
    result = evaluate_content_policy(_ctx(secret_findings=["secret_like_content_detected"]))
    assert result.effect == "needs_human_review"
    assert result.decision_code == "secret_like_input"


def test_injection_payload_needs_review():
    result = evaluate_content_policy(_ctx(injection_findings=["prompt_injection_pattern_detected"]))
    assert result.effect == "needs_human_review"
    assert result.decision_code == "prompt_injection_like_input"


def test_blocked_lifecycle_denies():
    result = evaluate_mutation_policy(_ctx(lifecycle_status="blocked"))
    assert result.effect == "deny"
    assert result.decision_code == "invalid_state_transition"


def test_blocked_gate_denies():
    result = evaluate_mutation_policy(_ctx(gate_result="blocked"))
    assert result.effect == "deny"
    assert result.decision_code == "gate_not_satisfied"


def test_valid_artifact_access_allowed():
    result = evaluate_policy(_ctx(action_name="view_artifact"))
    assert result.effect == "allow"


def test_policy_is_deterministic():
    ctx = _ctx()
    r1 = evaluate_policy(ctx)
    r2 = evaluate_policy(ctx)
    assert r1.effect == r2.effect
    assert r1.decision_code == r2.decision_code
