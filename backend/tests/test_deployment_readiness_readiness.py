"""Tests for deterministic Deployment Readiness evaluation."""

import pytest

from app.deployment_readiness.readiness import (
    DeploymentReadinessStatus,
    evaluate_deployment_readiness,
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
        "security_test_plan_status": "approved",
        "security_test_plan_gate_result": "ready",
        "test_plan_diff_hash": diff_hash,
        "code_review_diff_hash": diff_hash,
        "security_test_plan_diff_hash": diff_hash,
        "submitted_diff_hash": diff_hash,
    }


def test_all_approved_returns_ready():
    result = evaluate_deployment_readiness(**_all_approved_params())
    assert result.status == DeploymentReadinessStatus.ready_for_release_preparation
    assert result.allows_generation is True


def test_unapproved_planning_draft_blocks():
    params = _all_approved_params()
    params["planning_draft_status"] = "generated"
    result = evaluate_deployment_readiness(**params)
    assert result.status == DeploymentReadinessStatus.blocked
    assert result.allows_generation is False


def test_unapproved_design_blocks():
    params = _all_approved_params()
    params["design_artifact_status"] = "generated"
    result = evaluate_deployment_readiness(**params)
    assert result.status == DeploymentReadinessStatus.blocked


def test_unapproved_security_review_blocks():
    params = _all_approved_params()
    params["security_review_status"] = "rejected"
    result = evaluate_deployment_readiness(**params)
    assert result.status == DeploymentReadinessStatus.blocked


def test_unapproved_development_plan_blocks():
    params = _all_approved_params()
    params["development_plan_status"] = "generated"
    result = evaluate_deployment_readiness(**params)
    assert result.status == DeploymentReadinessStatus.blocked


def test_unapproved_code_review_blocks():
    params = _all_approved_params()
    params["code_review_status"] = "generated"
    result = evaluate_deployment_readiness(**params)
    assert result.status == DeploymentReadinessStatus.blocked


def test_code_review_gate_fail_blocks():
    params = _all_approved_params()
    params["code_review_gate_result"] = "fail"
    result = evaluate_deployment_readiness(**params)
    assert result.status == DeploymentReadinessStatus.blocked


def test_unapproved_test_plan_blocks():
    params = _all_approved_params()
    params["test_plan_status"] = "generated"
    result = evaluate_deployment_readiness(**params)
    assert result.status == DeploymentReadinessStatus.blocked


def test_unapproved_security_test_plan_blocks():
    params = _all_approved_params()
    params["security_test_plan_status"] = "generated"
    result = evaluate_deployment_readiness(**params)
    assert result.status == DeploymentReadinessStatus.blocked


def test_security_test_plan_gate_not_ready_blocks():
    params = _all_approved_params()
    params["security_test_plan_gate_result"] = "changes_requested"
    result = evaluate_deployment_readiness(**params)
    assert result.status == DeploymentReadinessStatus.blocked


def test_diff_hash_mismatch_security_test_plan_blocks():
    params = _all_approved_params()
    params["security_test_plan_diff_hash"] = "different_hash"
    result = evaluate_deployment_readiness(**params)
    assert result.status == DeploymentReadinessStatus.blocked


def test_diff_hash_mismatch_test_plan_blocks():
    params = _all_approved_params()
    params["test_plan_diff_hash"] = "different_hash"
    result = evaluate_deployment_readiness(**params)
    assert result.status == DeploymentReadinessStatus.blocked


def test_diff_hash_mismatch_code_review_blocks():
    params = _all_approved_params()
    params["code_review_diff_hash"] = "different_hash"
    result = evaluate_deployment_readiness(**params)
    assert result.status == DeploymentReadinessStatus.blocked


def test_multiple_blockers_accumulated():
    params = _all_approved_params()
    params["planning_draft_status"] = "generated"
    params["code_review_gate_result"] = "fail"
    result = evaluate_deployment_readiness(**params)
    assert result.status == DeploymentReadinessStatus.blocked
    assert len(result.blockers) >= 2


def test_none_security_test_plan_diff_hash_not_blocked():
    """If stp diff hash is None, skip that check."""
    params = _all_approved_params()
    params["security_test_plan_diff_hash"] = None
    result = evaluate_deployment_readiness(**params)
    assert result.status == DeploymentReadinessStatus.ready_for_release_preparation
