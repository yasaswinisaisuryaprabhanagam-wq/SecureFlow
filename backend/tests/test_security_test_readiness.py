"""Tests for deterministic Security Test Readiness evaluation."""

import pytest

from app.security_test_plans.readiness import (
    SecurityTestReadinessStatus,
    evaluate_security_test_readiness,
)


def _all_approved_params(diff_hash: str = "abc123") -> dict:
    """Return params where everything is approved and hashes match."""
    return {
        "planning_draft_status": "approved",
        "design_artifact_status": "approved",
        "security_review_status": "approved",
        "development_plan_status": "approved",
        "code_review_status": "approved",
        "code_review_gate_result": "pass",
        "test_plan_status": "approved",
        "test_plan_diff_hash": diff_hash,
        "code_review_diff_hash": diff_hash,
        "submitted_diff_hash": diff_hash,
    }


def test_all_approved_returns_ready():
    result = evaluate_security_test_readiness(**_all_approved_params())
    assert result.status == SecurityTestReadinessStatus.ready_for_security_test_authoring
    assert result.allows_generation is True


def test_unapproved_planning_draft_blocks():
    params = _all_approved_params()
    params["planning_draft_status"] = "generated"
    result = evaluate_security_test_readiness(**params)
    assert result.status == SecurityTestReadinessStatus.blocked
    assert result.allows_generation is False


def test_unapproved_design_artifact_blocks():
    params = _all_approved_params()
    params["design_artifact_status"] = "generated"
    result = evaluate_security_test_readiness(**params)
    assert result.status == SecurityTestReadinessStatus.blocked


def test_unapproved_security_review_blocks():
    params = _all_approved_params()
    params["security_review_status"] = "generated"
    result = evaluate_security_test_readiness(**params)
    assert result.status == SecurityTestReadinessStatus.blocked


def test_unapproved_development_plan_blocks():
    params = _all_approved_params()
    params["development_plan_status"] = "generated"
    result = evaluate_security_test_readiness(**params)
    assert result.status == SecurityTestReadinessStatus.blocked


def test_unapproved_code_review_blocks():
    params = _all_approved_params()
    params["code_review_status"] = "generated"
    result = evaluate_security_test_readiness(**params)
    assert result.status == SecurityTestReadinessStatus.blocked


def test_code_review_gate_changes_requested_blocks():
    params = _all_approved_params()
    params["code_review_gate_result"] = "changes_requested"
    result = evaluate_security_test_readiness(**params)
    assert result.status == SecurityTestReadinessStatus.blocked


def test_code_review_gate_blocked_blocks():
    params = _all_approved_params()
    params["code_review_gate_result"] = "blocked"
    result = evaluate_security_test_readiness(**params)
    assert result.status == SecurityTestReadinessStatus.blocked


def test_code_review_gate_needs_human_review_blocks():
    params = _all_approved_params()
    params["code_review_gate_result"] = "needs_human_review"
    result = evaluate_security_test_readiness(**params)
    assert result.status == SecurityTestReadinessStatus.blocked


def test_unapproved_test_plan_blocks():
    params = _all_approved_params()
    params["test_plan_status"] = "generated"
    result = evaluate_security_test_readiness(**params)
    assert result.status == SecurityTestReadinessStatus.blocked


def test_test_plan_diff_hash_mismatch_blocks():
    params = _all_approved_params()
    params["submitted_diff_hash"] = "different_hash"
    result = evaluate_security_test_readiness(**params)
    assert result.status == SecurityTestReadinessStatus.blocked
    assert any("test plan" in b for b in result.blockers)


def test_code_review_diff_hash_mismatch_blocks():
    params = _all_approved_params()
    params["code_review_diff_hash"] = "different_hash"
    result = evaluate_security_test_readiness(**params)
    assert result.status == SecurityTestReadinessStatus.blocked
    assert any("code review" in b for b in result.blockers)


def test_multiple_blockers_reported():
    params = _all_approved_params()
    params["planning_draft_status"] = "rejected"
    params["code_review_gate_result"] = "blocked"
    result = evaluate_security_test_readiness(**params)
    assert result.status == SecurityTestReadinessStatus.blocked
    assert len(result.blockers) >= 2
