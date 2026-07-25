"""Release eligibility builder.

Determines whether a project is eligible for release based on
orchestrator state, policy, and artifact approvals.
"""

from dataclasses import dataclass, field
from typing import Optional

from app.orchestration.chain import ProjectArtifactChain
from app.orchestration.gate import evaluate_orchestration_gate
from app.orchestration.state import evaluate_project_sdlc_state


@dataclass
class ReleaseEligibility:
    status: str  # eligible | ineligible | needs_human_review
    blockers: list[dict] = field(default_factory=list)
    warnings: list[dict] = field(default_factory=list)
    safe_context: dict = field(default_factory=dict)
    reasons: list[str] = field(default_factory=list)


def build_release_eligibility(chain: ProjectArtifactChain | None) -> ReleaseEligibility:
    """Build release eligibility from the artifact chain."""
    if chain is None:
        return ReleaseEligibility(
            status="ineligible",
            blockers=[{"code": "no_project", "message": "Project not found.", "category": "ownership"}],
            reasons=["Project not accessible."],
        )

    state = evaluate_project_sdlc_state(chain)
    gate = evaluate_orchestration_gate(state)

    blockers = []
    warnings = []
    reasons = []

    # Check each stage
    if chain.planning.status != "approved":
        blockers.append({"code": "planning_not_approved", "message": "Planning draft not approved.", "category": "artifact"})
        reasons.append("Planning draft must be approved.")

    if chain.design.status != "approved":
        blockers.append({"code": "design_not_approved", "message": "Design artifact not approved.", "category": "artifact"})
        reasons.append("Design artifact must be approved.")

    if chain.security_review.status != "approved":
        blockers.append({"code": "security_review_not_approved", "message": "Security review not approved.", "category": "artifact"})
        reasons.append("Security review must be approved.")
    elif chain.security_review.gate_result == "fail":
        blockers.append({"code": "security_gate_failed", "message": "Security review gate failed.", "category": "gate"})
        reasons.append("Security review gate must pass.")

    if chain.development_plan.status != "approved":
        blockers.append({"code": "dev_plan_not_approved", "message": "Development plan not approved.", "category": "artifact"})
        reasons.append("Development plan must be approved.")

    if chain.code_review.status != "approved":
        blockers.append({"code": "code_review_not_approved", "message": "Code review not approved.", "category": "artifact"})
        reasons.append("Code review must be approved.")
    elif chain.code_review.gate_result and chain.code_review.gate_result != "pass":
        blockers.append({"code": "code_review_gate_not_pass", "message": "Code review gate is not pass.", "category": "gate"})
        reasons.append("Code review gate must be pass.")

    if chain.test_plan.status != "approved":
        blockers.append({"code": "test_plan_not_approved", "message": "Test plan not approved.", "category": "artifact"})
        reasons.append("Test plan must be approved.")

    if chain.security_test_plan.status != "approved":
        blockers.append({"code": "security_test_not_approved", "message": "Security test plan not approved.", "category": "artifact"})
        reasons.append("Security test plan must be approved.")
    elif chain.security_test_plan.gate_result and chain.security_test_plan.gate_result != "ready":
        blockers.append({"code": "security_test_gate_not_ready", "message": "Security test plan gate not ready.", "category": "gate"})
        reasons.append("Security test plan gate must be ready.")

    if chain.deployment_readiness.status != "approved":
        blockers.append({"code": "deployment_not_approved", "message": "Deployment readiness not approved.", "category": "artifact"})
        reasons.append("Deployment readiness must be approved.")
    elif chain.deployment_readiness.gate_result and chain.deployment_readiness.gate_result != "ready":
        blockers.append({"code": "deployment_gate_not_ready", "message": "Deployment readiness gate not ready.", "category": "gate"})
        reasons.append("Deployment readiness gate must be ready.")

    # Gate check
    if gate == "blocked":
        blockers.append({"code": "orchestration_blocked", "message": "Orchestration gate is blocked.", "category": "gate"})
        reasons.append("Orchestration gate must not be blocked.")
    elif gate == "needs_human_review":
        warnings.append({"code": "orchestration_review", "message": "Orchestration gate needs human review.", "category": "gate"})

    # Determine status
    if blockers:
        status = "ineligible"
    elif warnings:
        status = "needs_human_review"
    else:
        status = "eligible"

    safe_ctx = {
        "all_artifacts_approved": len(blockers) == 0,
        "gate_ok": gate in ("can_continue", "release_ready"),
        "release_ready": state.current_stage == "release_ready",
        "has_blockers": len(blockers) > 0,
    }

    return ReleaseEligibility(
        status=status, blockers=blockers, warnings=warnings,
        safe_context=safe_ctx, reasons=reasons,
    )
