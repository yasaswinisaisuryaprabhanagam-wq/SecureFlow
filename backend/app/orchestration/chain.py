"""Deterministic artifact chain builder for a project.

Builds the best-known artifact chain by querying each SDLC stage.
Does not modify artifacts. Does not approve or delete anything.
"""

from dataclasses import dataclass, field
from typing import Optional

from sqlalchemy import select, func as sa_func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    CodeReviewArtifact,
    DeploymentReadinessArtifact,
    DesignArtifact,
    DevelopmentPlanArtifact,
    PlanningDraft,
    Project,
    SecurityReviewArtifact,
    SecurityTestPlanArtifact,
    TestPlanArtifact,
    User,
)


@dataclass
class ArtifactInfo:
    """Summary of an artifact at a given stage."""
    id: Optional[str] = None
    title: Optional[str] = None
    status: str = "missing"  # missing|generated|approved|rejected|failed|blocked
    gate_result: Optional[str] = None
    readiness_result: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    notes: list[str] = field(default_factory=list)


@dataclass
class ProjectArtifactChain:
    """The best-known artifact chain for a project."""
    project_id: str
    project_name: str
    project_description: Optional[str]
    planning: ArtifactInfo = field(default_factory=ArtifactInfo)
    design: ArtifactInfo = field(default_factory=ArtifactInfo)
    security_review: ArtifactInfo = field(default_factory=ArtifactInfo)
    development_plan: ArtifactInfo = field(default_factory=ArtifactInfo)
    code_review: ArtifactInfo = field(default_factory=ArtifactInfo)
    test_plan: ArtifactInfo = field(default_factory=ArtifactInfo)
    security_test_plan: ArtifactInfo = field(default_factory=ArtifactInfo)
    deployment_readiness: ArtifactInfo = field(default_factory=ArtifactInfo)
    ambiguous_stages: list[str] = field(default_factory=list)


def _ts(dt) -> Optional[str]:
    return dt.isoformat() if dt else None


def _artifact_status(artifact) -> str:
    """Map model status string to chain status."""
    s = artifact.status if artifact else "missing"
    if s in ("generated", "approved", "rejected", "failed", "blocked"):
        return s
    return "generated"


async def build_project_artifact_chain(
    project_id: str,
    current_user: User,
    db: AsyncSession,
) -> Optional[ProjectArtifactChain]:
    """Build the deterministic artifact chain for a project.

    Returns None if the project doesn't exist or isn't owned by current_user.
    """
    result = await db.execute(
        select(Project).where(
            Project.id == project_id,
            Project.owner_id == current_user.id,
        )
    )
    project = result.scalar_one_or_none()
    if project is None:
        return None

    chain = ProjectArtifactChain(
        project_id=project.id,
        project_name=project.name,
        project_description=project.description,
    )

    # --- Planning ---
    approved_planning = await _get_latest(
        db, PlanningDraft, project_id, status="approved"
    )
    if approved_planning:
        chain.planning = _build_info(approved_planning)
    else:
        generated_planning = await _get_latest(
            db, PlanningDraft, project_id, status="generated"
        )
        if generated_planning:
            ambig = await _check_ambiguity(
                db, PlanningDraft, project_id, status="generated"
            )
            if ambig:
                chain.ambiguous_stages.append("planning")
            chain.planning = _build_info(generated_planning)
        # else remains missing

    if chain.planning.status != "approved":
        return chain  # No point checking further

    planning_id = chain.planning.id

    # --- Design ---
    approved_design = await _get_latest_linked(
        db, DesignArtifact, project_id, "planning_draft_id", planning_id, status="approved"
    )
    if not approved_design:
        approved_design = await _get_latest(
            db, DesignArtifact, project_id, status="approved"
        )
    if approved_design:
        chain.design = _build_info(approved_design)
    else:
        generated_design = await _get_latest(
            db, DesignArtifact, project_id, status="generated"
        )
        if generated_design:
            ambig = await _check_ambiguity(
                db, DesignArtifact, project_id, status="generated"
            )
            if ambig:
                chain.ambiguous_stages.append("design")
            chain.design = _build_info(generated_design)

    if chain.design.status != "approved":
        return chain

    design_id = chain.design.id

    # --- Security Review ---
    approved_sr = await _get_latest_linked(
        db, SecurityReviewArtifact, project_id,
        "design_artifact_id", design_id, status="approved"
    )
    if not approved_sr:
        approved_sr = await _get_latest(
            db, SecurityReviewArtifact, project_id, status="approved"
        )
    if approved_sr:
        chain.security_review = _build_info(approved_sr, gate_attr="gate_result")
    else:
        generated_sr = await _get_latest(
            db, SecurityReviewArtifact, project_id, status="generated"
        )
        if generated_sr:
            ambig = await _check_ambiguity(
                db, SecurityReviewArtifact, project_id, status="generated"
            )
            if ambig:
                chain.ambiguous_stages.append("security_review")
            chain.security_review = _build_info(generated_sr, gate_attr="gate_result")

    if chain.security_review.status != "approved":
        return chain

    sr_gate = chain.security_review.gate_result
    if sr_gate == "fail":
        chain.security_review.notes.append("Security gate failed — blocks downstream stages.")
        return chain

    # --- Development Plan ---
    approved_dp = await _get_latest_linked(
        db, DevelopmentPlanArtifact, project_id,
        "security_review_id", chain.security_review.id, status="approved"
    )
    if not approved_dp:
        approved_dp = await _get_latest(
            db, DevelopmentPlanArtifact, project_id, status="approved"
        )
    if approved_dp:
        chain.development_plan = _build_info(approved_dp)
    else:
        generated_dp = await _get_latest(
            db, DevelopmentPlanArtifact, project_id, status="generated"
        )
        if generated_dp:
            ambig = await _check_ambiguity(
                db, DevelopmentPlanArtifact, project_id, status="generated"
            )
            if ambig:
                chain.ambiguous_stages.append("development_plan")
            chain.development_plan = _build_info(generated_dp)

    if chain.development_plan.status != "approved":
        return chain

    dp_id = chain.development_plan.id

    # --- Code Review ---
    approved_cr = await _get_latest_linked(
        db, CodeReviewArtifact, project_id,
        "development_plan_id", dp_id, status="approved"
    )
    if not approved_cr:
        approved_cr = await _get_latest(
            db, CodeReviewArtifact, project_id, status="approved"
        )
    if approved_cr:
        chain.code_review = _build_info(approved_cr, gate_attr="gate_result")
    else:
        generated_cr = await _get_latest(
            db, CodeReviewArtifact, project_id, status="generated"
        )
        if generated_cr:
            ambig = await _check_ambiguity(
                db, CodeReviewArtifact, project_id, status="generated"
            )
            if ambig:
                chain.ambiguous_stages.append("code_review")
            chain.code_review = _build_info(generated_cr, gate_attr="gate_result")

    if chain.code_review.status != "approved":
        return chain

    if chain.code_review.gate_result != "pass":
        chain.code_review.notes.append("Code review gate is not 'pass' — blocks downstream.")
        return chain

    cr_id = chain.code_review.id

    # --- Test Plan ---
    approved_tp = await _get_latest_linked(
        db, TestPlanArtifact, project_id,
        "code_review_id", cr_id, status="approved"
    )
    if not approved_tp:
        approved_tp = await _get_latest(
            db, TestPlanArtifact, project_id, status="approved"
        )
    if approved_tp:
        chain.test_plan = _build_info(approved_tp)
    else:
        generated_tp = await _get_latest(
            db, TestPlanArtifact, project_id, status="generated"
        )
        if generated_tp:
            ambig = await _check_ambiguity(
                db, TestPlanArtifact, project_id, status="generated"
            )
            if ambig:
                chain.ambiguous_stages.append("test_plan")
            chain.test_plan = _build_info(generated_tp)

    if chain.test_plan.status != "approved":
        return chain

    tp_id = chain.test_plan.id

    # --- Security Test Plan ---
    approved_stp = await _get_latest_linked(
        db, SecurityTestPlanArtifact, project_id,
        "test_plan_id", tp_id, status="approved"
    )
    if not approved_stp:
        approved_stp = await _get_latest(
            db, SecurityTestPlanArtifact, project_id, status="approved"
        )
    if approved_stp:
        chain.security_test_plan = _build_info(
            approved_stp, gate_attr="plan_gate_result"
        )
    else:
        generated_stp = await _get_latest(
            db, SecurityTestPlanArtifact, project_id, status="generated"
        )
        if generated_stp:
            ambig = await _check_ambiguity(
                db, SecurityTestPlanArtifact, project_id, status="generated"
            )
            if ambig:
                chain.ambiguous_stages.append("security_test_plan")
            chain.security_test_plan = _build_info(
                generated_stp, gate_attr="plan_gate_result"
            )

    if chain.security_test_plan.status != "approved":
        return chain

    if chain.security_test_plan.gate_result != "ready":
        chain.security_test_plan.notes.append(
            "Security test plan gate is not 'ready' — blocks downstream."
        )
        return chain

    stp_id = chain.security_test_plan.id

    # --- Deployment Readiness ---
    approved_dr = await _get_latest_linked(
        db, DeploymentReadinessArtifact, project_id,
        "security_test_plan_id", stp_id, status="approved"
    )
    if not approved_dr:
        approved_dr = await _get_latest(
            db, DeploymentReadinessArtifact, project_id, status="approved"
        )
    if approved_dr:
        chain.deployment_readiness = _build_info(
            approved_dr, gate_attr="deployment_gate_result"
        )
    else:
        generated_dr = await _get_latest(
            db, DeploymentReadinessArtifact, project_id, status="generated"
        )
        if generated_dr:
            ambig = await _check_ambiguity(
                db, DeploymentReadinessArtifact, project_id, status="generated"
            )
            if ambig:
                chain.ambiguous_stages.append("deployment_readiness")
            chain.deployment_readiness = _build_info(
                generated_dr, gate_attr="deployment_gate_result"
            )

    return chain


def _build_info(artifact, gate_attr: Optional[str] = None) -> ArtifactInfo:
    """Build ArtifactInfo from a model instance."""
    info = ArtifactInfo(
        id=artifact.id,
        title=artifact.title,
        status=_artifact_status(artifact),
        created_at=_ts(artifact.created_at),
        updated_at=_ts(artifact.updated_at),
    )
    if gate_attr and hasattr(artifact, gate_attr):
        info.gate_result = getattr(artifact, gate_attr)
    if hasattr(artifact, "readiness_result") and artifact.readiness_result:
        info.readiness_result = artifact.readiness_result
    return info


async def _get_latest(db: AsyncSession, model, project_id: str, status: str):
    """Get the most recent artifact of given status for a project."""
    result = await db.execute(
        select(model)
        .where(model.project_id == project_id, model.status == status)
        .order_by(model.created_at.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()


async def _get_latest_linked(
    db: AsyncSession, model, project_id: str,
    fk_attr: str, fk_value: str, status: str,
):
    """Get the most recent artifact of given status linked to a parent artifact."""
    fk_col = getattr(model, fk_attr, None)
    if fk_col is None:
        return None
    result = await db.execute(
        select(model)
        .where(model.project_id == project_id, fk_col == fk_value, model.status == status)
        .order_by(model.created_at.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()


async def _check_ambiguity(
    db: AsyncSession, model, project_id: str, status: str,
) -> bool:
    """Check if there are multiple artifacts of the same status (ambiguous)."""
    result = await db.execute(
        select(sa_func.count())
        .select_from(model)
        .where(model.project_id == project_id, model.status == status)
    )
    count = result.scalar_one()
    return count > 1
