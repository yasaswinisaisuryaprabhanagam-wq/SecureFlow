"""Operations dashboard metrics builder."""

from app.orchestration.chain import ProjectArtifactChain


def build_operations_metrics(chain: ProjectArtifactChain | None) -> dict:
    """Build deterministic operations metrics from the artifact chain."""
    if chain is None:
        return _empty_metrics()

    stages = [
        chain.planning, chain.design, chain.security_review,
        chain.development_plan, chain.code_review, chain.test_plan,
        chain.security_test_plan, chain.deployment_readiness,
    ]
    approved = sum(1 for s in stages if s.status == "approved")
    total = len(stages)
    completion = int((approved / total) * 100) if total else 0

    return {
        "artifact_completion_percent": completion,
        "total_approved_artifacts": approved,
        "total_blocked_items": sum(1 for s in stages if s.status in ("blocked", "failed")),
        "total_stale_items": 0,
        "total_failed_items": sum(1 for s in stages if s.status == "failed"),
        "total_pending_approvals": sum(1 for s in stages if s.status == "generated"),
        "policy_denial_count": 0,
        "release_rejection_count": 0,
        "deployment_failure_count": 0,
    }


def _empty_metrics() -> dict:
    return {
        "artifact_completion_percent": 0,
        "total_approved_artifacts": 0,
        "total_blocked_items": 0,
        "total_stale_items": 0,
        "total_failed_items": 0,
        "total_pending_approvals": 0,
        "policy_denial_count": 0,
        "release_rejection_count": 0,
        "deployment_failure_count": 0,
    }
