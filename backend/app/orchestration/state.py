"""Deterministic SDLC state evaluator.

Evaluates the project lifecycle state from the artifact chain.
Does not call LLM. Does not modify artifacts. Does not trust external input.
"""

from dataclasses import dataclass, field
from typing import Optional

from app.orchestration.chain import ProjectArtifactChain

# Ordered SDLC stages for completion calculation
_STAGES = [
    "planning",
    "design",
    "security_review",
    "development_plan",
    "code_review",
    "test_plan",
    "security_test_plan",
    "deployment_readiness",
]

# Weight per approved stage for completion percent (each ~12.5%)
_STAGE_WEIGHT = 100 // len(_STAGES)


@dataclass
class StageResult:
    stage: str
    status: str  # missing|generated|approved|rejected|failed|blocked|ambiguous
    artifact_id: Optional[str] = None
    artifact_title: Optional[str] = None
    gate_result: Optional[str] = None
    readiness_result: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    notes: list[str] = field(default_factory=list)


@dataclass
class ProjectSDLCState:
    current_stage: str
    lifecycle_status: str
    completion_percent: int
    next_action_type: Optional[str]
    stage_results: list[StageResult]
    canonical_chain: dict
    ambiguous_stages: list[str]


def evaluate_project_sdlc_state(chain: ProjectArtifactChain) -> ProjectSDLCState:
    """Evaluate deterministic SDLC state from the artifact chain.

    Returns the current stage, lifecycle status, completion, and per-stage results.
    """
    canonical_chain = _build_canonical_chain(chain)

    # Handle ambiguity
    if chain.ambiguous_stages:
        stage_results = _build_stage_results(chain)
        completion = _calculate_completion(stage_results)
        return ProjectSDLCState(
            current_stage="needs_human_review",
            lifecycle_status="needs_human_review",
            completion_percent=completion,
            next_action_type="resolve_artifact_ambiguity",
            stage_results=stage_results,
            canonical_chain=canonical_chain,
            ambiguous_stages=chain.ambiguous_stages,
        )

    # _determine_stage may add notes to chain objects, so build stage_results after
    current_stage, next_action, lifecycle = _determine_stage(chain)
    stage_results = _build_stage_results(chain)
    completion = _calculate_completion(stage_results)

    return ProjectSDLCState(
        current_stage=current_stage,
        lifecycle_status=lifecycle,
        completion_percent=completion,
        next_action_type=next_action,
        stage_results=stage_results,
        canonical_chain=canonical_chain,
        ambiguous_stages=[],
    )


def _determine_stage(chain: ProjectArtifactChain):
    """Walk the chain to find the current stage, next action, and lifecycle status."""
    p = chain.planning
    d = chain.design
    sr = chain.security_review
    dp = chain.development_plan
    cr = chain.code_review
    tp = chain.test_plan
    stp = chain.security_test_plan
    dr = chain.deployment_readiness

    # Planning
    if p.status == "missing":
        return "planning_needed", "generate_planning_draft", "not_started"
    if p.status != "approved":
        return "planning_ready_for_approval", "approve_or_reject_planning_draft", "in_progress"

    # Design
    if d.status == "missing":
        return "design_needed", "generate_design_artifact", "in_progress"
    if d.status != "approved":
        return "design_ready_for_approval", "approve_or_reject_design_artifact", "in_progress"

    # Security Review
    if sr.status == "missing":
        return "security_design_review_needed", "generate_security_review", "in_progress"
    if sr.status != "approved":
        if sr.gate_result == "fail":
            sr.notes.append("Security gate failed — address findings before approval.")
        return (
            "security_design_review_ready_for_approval",
            "approve_or_reject_security_review",
            "in_progress",
        )
    # Approved but gate fail blocks downstream
    if sr.gate_result == "fail":
        return "blocked", None, "blocked"

    # Development Plan
    if dp.status == "missing":
        return "development_plan_needed", "generate_development_plan", "in_progress"
    if dp.status != "approved":
        return (
            "development_plan_ready_for_approval",
            "approve_or_reject_development_plan",
            "in_progress",
        )

    # Code Review
    if cr.status == "missing":
        return "code_review_needed", "generate_code_review", "in_progress"
    if cr.status != "approved":
        if cr.gate_result and cr.gate_result != "pass":
            cr.notes.append(f"Code review gate is '{cr.gate_result}' — approval blocked.")
        return (
            "code_review_ready_for_approval",
            "approve_or_reject_code_review",
            "in_progress",
        )
    # Approved but gate not pass blocks downstream
    if cr.gate_result and cr.gate_result != "pass":
        return "blocked", None, "blocked"

    # Test Plan
    if tp.status == "missing":
        return "test_plan_needed", "generate_test_plan", "in_progress"
    if tp.status != "approved":
        return (
            "test_plan_ready_for_approval",
            "approve_or_reject_test_plan",
            "in_progress",
        )

    # Security Test Plan
    if stp.status == "missing":
        return "security_test_plan_needed", "generate_security_test_plan", "in_progress"
    if stp.status != "approved":
        if stp.gate_result and stp.gate_result != "ready":
            stp.notes.append(
                f"Security test plan gate is '{stp.gate_result}' — approval blocked."
            )
        return (
            "security_test_plan_ready_for_approval",
            "approve_or_reject_security_test_plan",
            "in_progress",
        )
    if stp.gate_result and stp.gate_result != "ready":
        return "blocked", None, "blocked"

    # Deployment Readiness
    if dr.status == "missing":
        return (
            "deployment_readiness_needed",
            "generate_deployment_readiness",
            "in_progress",
        )
    if dr.status != "approved":
        if dr.gate_result and dr.gate_result != "ready":
            dr.notes.append(
                f"Deployment readiness gate is '{dr.gate_result}' — approval blocked."
            )
        return (
            "deployment_readiness_ready_for_approval",
            "approve_or_reject_deployment_readiness",
            "in_progress",
        )
    if dr.gate_result and dr.gate_result != "ready":
        return "blocked", None, "blocked"

    # All approved and gates satisfied
    return (
        "release_ready",
        "prepare_manual_release_or_future_deployment_execution",
        "release_ready",
    )


def _build_stage_results(chain: ProjectArtifactChain) -> list[StageResult]:
    """Build per-stage results from the chain."""
    infos = [
        ("planning", chain.planning),
        ("design", chain.design),
        ("security_review", chain.security_review),
        ("development_plan", chain.development_plan),
        ("code_review", chain.code_review),
        ("test_plan", chain.test_plan),
        ("security_test_plan", chain.security_test_plan),
        ("deployment_readiness", chain.deployment_readiness),
    ]
    results = []
    for stage_name, info in infos:
        status = info.status
        if stage_name in chain.ambiguous_stages:
            status = "ambiguous"
        results.append(
            StageResult(
                stage=stage_name,
                status=status,
                artifact_id=info.id,
                artifact_title=info.title,
                gate_result=info.gate_result,
                readiness_result=info.readiness_result,
                created_at=info.created_at,
                updated_at=info.updated_at,
                notes=list(info.notes),
            )
        )
    return results


def _build_canonical_chain(chain: ProjectArtifactChain) -> dict:
    return {
        "planning_draft_id": chain.planning.id,
        "design_artifact_id": chain.design.id,
        "security_review_id": chain.security_review.id,
        "development_plan_id": chain.development_plan.id,
        "code_review_id": chain.code_review.id,
        "test_plan_id": chain.test_plan.id,
        "security_test_plan_id": chain.security_test_plan.id,
        "deployment_readiness_id": chain.deployment_readiness.id,
    }


def _calculate_completion(stage_results: list[StageResult]) -> int:
    """Calculate percent complete based on approved stages."""
    approved_count = sum(1 for sr in stage_results if sr.status == "approved")
    return min(100, approved_count * _STAGE_WEIGHT)
