"""Deterministic development readiness evaluator.

Computes readiness from the statuses and gate results of prerequisite artifacts.
Never trusts LLM output for readiness decisions.
"""

from enum import Enum

from app.models import DesignArtifact, PlanningDraft, SecurityReviewArtifact


class DevelopmentReadiness(str, Enum):
    ready = "ready"
    conditional_ready = "conditional_ready"
    blocked = "blocked"
    needs_human_review = "needs_human_review"


class DevelopmentReadinessResult:
    """Result of a development readiness evaluation."""

    def __init__(self, status: DevelopmentReadiness, reason: str):
        self.status = status
        self.reason = reason

    @property
    def allows_generation(self) -> bool:
        return self.status in (DevelopmentReadiness.ready, DevelopmentReadiness.conditional_ready)


def evaluate_development_readiness(
    planning_draft: PlanningDraft,
    design_artifact: DesignArtifact,
    security_review: SecurityReviewArtifact,
) -> DevelopmentReadinessResult:
    """Compute deterministic development readiness from prerequisite artifacts.

    Rules (applied in priority order):
    1. Planning Draft must be approved → otherwise blocked
    2. Design Artifact must be approved → otherwise blocked
    3. Security Review must be approved → otherwise blocked
    4. Security Review gate_result == 'fail' → blocked
    5. Security Review gate_result == 'needs_human_review' → needs_human_review
    6. Security Review gate_result == 'conditional_pass' → conditional_ready
    7. Security Review gate_result == 'pass' → ready
    """
    if planning_draft.status != "approved":
        return DevelopmentReadinessResult(
            DevelopmentReadiness.blocked,
            f"Planning draft must be approved. Current status: '{planning_draft.status}'",
        )

    if design_artifact.status != "approved":
        return DevelopmentReadinessResult(
            DevelopmentReadiness.blocked,
            f"Design artifact must be approved. Current status: '{design_artifact.status}'",
        )

    if security_review.status != "approved":
        return DevelopmentReadinessResult(
            DevelopmentReadiness.blocked,
            f"Security review must be approved. Current status: '{security_review.status}'",
        )

    gate = security_review.gate_result
    if gate == "fail":
        return DevelopmentReadinessResult(
            DevelopmentReadiness.blocked,
            "Security review gate result is 'fail'. Blocker/high findings must be resolved.",
        )

    if gate == "needs_human_review":
        return DevelopmentReadinessResult(
            DevelopmentReadiness.needs_human_review,
            "Security review gate result is 'needs_human_review'. Human review required.",
        )

    if gate == "conditional_pass":
        return DevelopmentReadinessResult(
            DevelopmentReadiness.conditional_ready,
            "Security review gate result is 'conditional_pass'. Medium findings acknowledged.",
        )

    # gate == "pass" or any other value treated as ready
    return DevelopmentReadinessResult(
        DevelopmentReadiness.ready,
        "All prerequisites approved and security gate passed.",
    )
