"""Deterministic Deployment Gate evaluation.

Evaluates the parsed LLM output to determine the deployment gate result.
This is computed by backend logic, NOT trusted from the LLM.
"""

from dataclasses import dataclass
from enum import Enum

from app.agents.deployment_readiness_schemas import DeploymentReadinessAgentOutput


class DeploymentGateStatus(str, Enum):
    ready = "ready"
    changes_requested = "changes_requested"
    blocked = "blocked"
    needs_human_review = "needs_human_review"


@dataclass
class DeploymentGateResult:
    status: DeploymentGateStatus
    reason: str

    @property
    def allows_approval(self) -> bool:
        return self.status == DeploymentGateStatus.ready


def evaluate_deployment_gate(
    output: DeploymentReadinessAgentOutput,
) -> DeploymentGateResult:
    """Evaluate the deployment gate result from validated output.

    Rules (priority order):
    1. Any blocker readiness finding → blocked
    2. Any high/medium finding marked required_before_deployment → changes_requested
    3. human_review_required in approval_requirements → needs_human_review
    4. manual_dba_review_needed → needs_human_review
    5. Required checklist items missing instructions → changes_requested
    6. Only low/info findings or no findings → ready
    """
    has_blocker = False
    has_required_high_medium = False
    has_human_review_dependency = False
    has_incomplete_checklist = False

    for finding in output.readiness_findings:
        if finding.severity.value == "blocker":
            has_blocker = True
        if finding.severity.value in ("high", "medium") and finding.required_before_deployment:
            has_required_high_medium = True

    # Check approval requirements
    if output.approval_requirements.human_review_required:
        has_human_review_dependency = True

    # Check DBA review
    if output.database_and_migration_plan.manual_dba_review_needed:
        has_human_review_dependency = True

    # Check required checklist items have instructions
    for item in output.release_checklist:
        if item.required and not item.instructions:
            has_incomplete_checklist = True

    if has_blocker:
        return DeploymentGateResult(
            status=DeploymentGateStatus.blocked,
            reason="Blocker-severity readiness finding detected.",
        )

    if has_required_high_medium:
        return DeploymentGateResult(
            status=DeploymentGateStatus.changes_requested,
            reason="High or medium readiness finding requires resolution before deployment.",
        )

    if has_incomplete_checklist:
        return DeploymentGateResult(
            status=DeploymentGateStatus.changes_requested,
            reason="Required release checklist item is missing instructions.",
        )

    if has_human_review_dependency:
        return DeploymentGateResult(
            status=DeploymentGateStatus.needs_human_review,
            reason="Human review or DBA review is required.",
        )

    return DeploymentGateResult(
        status=DeploymentGateStatus.ready,
        reason="No blocking findings. Deployment readiness is ready for approval.",
    )
