"""Deployment execution eligibility builder.

Consumes release governance, deployment readiness, and policy to determine
whether a project is eligible for deployment execution.
"""

from dataclasses import dataclass, field

from app.orchestration.chain import ProjectArtifactChain
from app.orchestration.gate import evaluate_orchestration_gate
from app.orchestration.state import evaluate_project_sdlc_state
from app.release_governance.eligibility import build_release_eligibility


@dataclass
class DeploymentExecutionEligibility:
    status: str  # eligible | ineligible | needs_human_review
    blockers: list[dict] = field(default_factory=list)
    warnings: list[dict] = field(default_factory=list)
    safe_context: dict = field(default_factory=dict)
    reasons: list[str] = field(default_factory=list)


def build_deployment_execution_eligibility(
    chain: ProjectArtifactChain | None,
    has_approved_release: bool = False,
) -> DeploymentExecutionEligibility:
    """Build deployment execution eligibility from upstream systems."""
    # First check release eligibility (all artifacts approved + gates)
    release_elig = build_release_eligibility(chain)

    blockers = []
    warnings = []
    reasons = []

    # Release eligibility must pass
    if release_elig.status == "ineligible":
        blockers.extend(release_elig.blockers)
        reasons.extend(release_elig.reasons)

    # Release governance must be approved
    if not has_approved_release:
        blockers.append({
            "code": "release_not_approved",
            "message": "No approved release governance proposal found.",
            "category": "release_governance",
        })
        reasons.append("Release governance must be approved before deployment.")

    # Inherit warnings
    warnings.extend(release_elig.warnings)

    if blockers:
        status = "ineligible"
    elif warnings:
        status = "needs_human_review"
    else:
        status = "eligible"

    safe_ctx = {
        "release_eligible": release_elig.status == "eligible",
        "release_approved": has_approved_release,
        "has_blockers": len(blockers) > 0,
        "ready_to_execute": status == "eligible",
    }

    return DeploymentExecutionEligibility(
        status=status, blockers=blockers, warnings=warnings,
        safe_context=safe_ctx, reasons=reasons,
    )
