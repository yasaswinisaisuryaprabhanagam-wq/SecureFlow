"""Deployment readiness artifact business logic."""

import hashlib
import json
from dataclasses import asdict
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.deployment_readiness_agent import DeploymentReadinessLLMProvider, run_deployment_readiness_agent
from app.agents.deployment_readiness_prompts import DEPLOYMENT_READINESS_AGENT_PROMPT_VERSION
from app.code_reviews.diff_parser import (
    DiffParseError,
    parse_unified_diff,
    summarize_parsed_diff,
)
from app.config import settings
from app.models import (
    AuditLog,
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
from app.deployment_readiness.gate import evaluate_deployment_gate
from app.deployment_readiness.readiness import (
    DeploymentReadinessStatus,
    evaluate_deployment_readiness,
)
from app.deployment_readiness.deployment_focus import build_deployment_focus


async def _get_project_for_user(
    db: AsyncSession, project_id: str, user: User
) -> Project | None:
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


async def _get_security_test_plan_for_user(
    db: AsyncSession, plan_id: str, user: User
) -> SecurityTestPlanArtifact | None:
    """Return a security test plan only if its project is owned by user."""
    result = await db.execute(
        select(SecurityTestPlanArtifact)
        .join(Project, SecurityTestPlanArtifact.project_id == Project.id)
        .where(SecurityTestPlanArtifact.id == plan_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


async def get_deployment_readiness_for_user(
    db: AsyncSession, artifact_id: str, user: User
) -> DeploymentReadinessArtifact | None:
    """Return a deployment readiness artifact only if its project is owned by user."""
    result = await db.execute(
        select(DeploymentReadinessArtifact)
        .join(Project, DeploymentReadinessArtifact.project_id == Project.id)
        .where(DeploymentReadinessArtifact.id == artifact_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


async def generate_deployment_readiness(
    db: AsyncSession,
    security_test_plan_id: str,
    title: str,
    target_environment: str,
    release_notes: str,
    diff_text: str,
    user: User,
    provider: DeploymentReadinessLLMProvider,
    provider_name: str,
    model_name: str,
) -> DeploymentReadinessArtifact | None:
    """Generate a deployment readiness artifact from an approved security test plan and diff.

    Returns None if security test plan not found/not owned.
    Raises ValueError for invalid preconditions.
    """
    stp = await _get_security_test_plan_for_user(db, security_test_plan_id, user)
    if stp is None:
        return None

    # Validate security test plan is approved
    if stp.status != "approved":
        raise ValueError("Security test plan must be approved")

    # Validate security test plan gate is ready
    if stp.plan_gate_result != "ready":
        raise ValueError(f"Security test plan gate must be 'ready', got '{stp.plan_gate_result}'")

    # Load the related code review
    cr_result = await db.execute(
        select(CodeReviewArtifact).where(CodeReviewArtifact.id == stp.code_review_id)
    )
    code_review = cr_result.scalar_one_or_none()
    if code_review is None:
        raise ValueError("Related code review not found")

    # Validate code review gate
    if code_review.gate_result != "pass":
        raise ValueError(f"Code review gate must be 'pass', got '{code_review.gate_result}'")

    # Load the related test plan
    tp_result = await db.execute(
        select(TestPlanArtifact).where(TestPlanArtifact.id == stp.test_plan_id)
    )
    test_plan = tp_result.scalar_one_or_none()
    if test_plan is None:
        raise ValueError("Related test plan not found")

    # Parse diff
    max_chars = settings.deployment_readiness_max_diff_chars
    try:
        parsed_diff = parse_unified_diff(diff_text, max_chars=max_chars)
    except DiffParseError as e:
        raise ValueError(f"Invalid diff: {e.message}")

    diff_summary = summarize_parsed_diff(parsed_diff)
    diff_summary_dict = asdict(diff_summary)

    # Compute diff hash
    diff_hash = hashlib.sha256(diff_text.encode()).hexdigest()

    # Build deployment focus
    dep_focus = build_deployment_focus(parsed_diff, target_environment=target_environment)
    dep_focus_dict = asdict(dep_focus)

    # Load related artifacts for readiness check
    dev_plan = None
    if stp.development_plan_id:
        dp_result = await db.execute(
            select(DevelopmentPlanArtifact).where(
                DevelopmentPlanArtifact.id == stp.development_plan_id
            )
        )
        dev_plan = dp_result.scalar_one_or_none()

    planning_draft_status = None
    design_artifact_status = None
    security_review_status = None

    if stp.planning_draft_id:
        p_result = await db.execute(
            select(PlanningDraft).where(PlanningDraft.id == stp.planning_draft_id)
        )
        pd = p_result.scalar_one_or_none()
        if pd:
            planning_draft_status = pd.status

    if stp.design_artifact_id:
        d_result = await db.execute(
            select(DesignArtifact).where(DesignArtifact.id == stp.design_artifact_id)
        )
        da = d_result.scalar_one_or_none()
        if da:
            design_artifact_status = da.status

    if stp.security_review_id:
        sr_result = await db.execute(
            select(SecurityReviewArtifact).where(
                SecurityReviewArtifact.id == stp.security_review_id
            )
        )
        sr = sr_result.scalar_one_or_none()
        if sr:
            security_review_status = sr.status

    # Evaluate readiness deterministically
    readiness = evaluate_deployment_readiness(
        planning_draft_status=planning_draft_status,
        design_artifact_status=design_artifact_status,
        security_review_status=security_review_status,
        development_plan_status=dev_plan.status if dev_plan else None,
        code_review_status=code_review.status,
        code_review_gate_result=code_review.gate_result,
        test_plan_status=test_plan.status,
        security_test_plan_status=stp.status,
        security_test_plan_gate_result=stp.plan_gate_result,
        test_plan_diff_hash=test_plan.diff_hash,
        code_review_diff_hash=code_review.diff_hash,
        security_test_plan_diff_hash=stp.diff_hash,
        submitted_diff_hash=diff_hash,
    )

    # If blocked, store failed artifact
    if not readiness.allows_generation:
        artifact = DeploymentReadinessArtifact(
            project_id=stp.project_id,
            planning_draft_id=stp.planning_draft_id,
            design_artifact_id=stp.design_artifact_id,
            security_review_id=stp.security_review_id,
            development_plan_id=stp.development_plan_id,
            code_review_id=stp.code_review_id,
            test_plan_id=stp.test_plan_id,
            security_test_plan_id=security_test_plan_id,
            owner_id=user.id,
            title=title.strip(),
            target_environment=target_environment,
            status="failed",
            readiness_result=readiness.status.value,
            code_review_gate_result=code_review.gate_result,
            security_test_plan_gate_result=stp.plan_gate_result,
            diff_hash=diff_hash,
            diff_summary_json=json.dumps(diff_summary_dict),
            deployment_focus_json=json.dumps(dep_focus_dict),
            error_message=readiness.reason,
            llm_provider=provider_name,
            llm_model=model_name,
            prompt_version=DEPLOYMENT_READINESS_AGENT_PROMPT_VERSION,
        )
        db.add(artifact)
        await db.flush()
        db.add(AuditLog(
            actor_user_id=user.id,
            project_id=stp.project_id,
            entity_type="deployment_readiness",
            entity_id=artifact.id,
            action="failed",
            metadata_json=json.dumps({
                "title": artifact.title,
                "target_environment": target_environment,
                "security_test_plan_id": security_test_plan_id,
                "readiness_result": readiness.status.value,
                "blockers": readiness.blockers,
                "diff_hash": diff_hash,
            }),
        ))
        await db.commit()
        await db.refresh(artifact)
        return artifact

    # Load all artifact outputs for LLM context
    planning_output = {}
    design_output = {}
    security_review_output = {}
    dev_plan_output = json.loads(dev_plan.output_json) if dev_plan and dev_plan.output_json else {}
    code_review_output = json.loads(code_review.output_json) if code_review.output_json else {}
    test_plan_output = json.loads(test_plan.output_json) if test_plan.output_json else {}
    security_test_plan_output = json.loads(stp.output_json) if stp.output_json else {}

    if stp.planning_draft_id:
        p_result = await db.execute(
            select(PlanningDraft).where(PlanningDraft.id == stp.planning_draft_id)
        )
        pd = p_result.scalar_one_or_none()
        if pd and pd.output_json:
            planning_output = json.loads(pd.output_json)

    if stp.design_artifact_id:
        d_result = await db.execute(
            select(DesignArtifact).where(DesignArtifact.id == stp.design_artifact_id)
        )
        da = d_result.scalar_one_or_none()
        if da and da.output_json:
            design_output = json.loads(da.output_json)

    if stp.security_review_id:
        sr_result = await db.execute(
            select(SecurityReviewArtifact).where(
                SecurityReviewArtifact.id == stp.security_review_id
            )
        )
        sr = sr_result.scalar_one_or_none()
        if sr and sr.output_json:
            security_review_output = json.loads(sr.output_json)

    # Get project info
    project = await db.execute(
        select(Project).where(Project.id == stp.project_id)
    )
    proj = project.scalar_one_or_none()

    # Call LLM
    agent_result = await run_deployment_readiness_agent(
        provider=provider,
        project_name=proj.name if proj else "Unknown",
        project_description=proj.description if proj else None,
        target_environment=target_environment,
        release_notes=release_notes,
        planning_output=planning_output,
        design_output=design_output,
        security_review_output=security_review_output,
        development_plan_output=dev_plan_output,
        code_review_output=code_review_output,
        test_plan_output=test_plan_output,
        security_test_plan_output=security_test_plan_output,
        diff_summary=diff_summary_dict,
        deployment_focus=dep_focus_dict,
    )

    if not agent_result.success:
        artifact = DeploymentReadinessArtifact(
            project_id=stp.project_id,
            planning_draft_id=stp.planning_draft_id,
            design_artifact_id=stp.design_artifact_id,
            security_review_id=stp.security_review_id,
            development_plan_id=stp.development_plan_id,
            code_review_id=stp.code_review_id,
            test_plan_id=stp.test_plan_id,
            security_test_plan_id=security_test_plan_id,
            owner_id=user.id,
            title=title.strip(),
            target_environment=target_environment,
            status="failed",
            readiness_result=readiness.status.value,
            code_review_gate_result=code_review.gate_result,
            security_test_plan_gate_result=stp.plan_gate_result,
            diff_hash=diff_hash,
            diff_summary_json=json.dumps(diff_summary_dict),
            deployment_focus_json=json.dumps(dep_focus_dict),
            error_message=agent_result.error_message,
            llm_provider=provider_name,
            llm_model=model_name,
            prompt_version=agent_result.prompt_version,
        )
        db.add(artifact)
        await db.flush()
        db.add(AuditLog(
            actor_user_id=user.id,
            project_id=stp.project_id,
            entity_type="deployment_readiness",
            entity_id=artifact.id,
            action="failed",
            metadata_json=json.dumps({
                "title": artifact.title,
                "target_environment": target_environment,
                "security_test_plan_id": security_test_plan_id,
                "error": agent_result.error_message,
                "diff_hash": diff_hash,
            }),
        ))
        await db.commit()
        await db.refresh(artifact)
        return artifact

    # Compute gate deterministically
    gate_result = evaluate_deployment_gate(agent_result.output)

    # Save successful artifact
    artifact = DeploymentReadinessArtifact(
        project_id=stp.project_id,
        planning_draft_id=stp.planning_draft_id,
        design_artifact_id=stp.design_artifact_id,
        security_review_id=stp.security_review_id,
        development_plan_id=stp.development_plan_id,
        code_review_id=stp.code_review_id,
        test_plan_id=stp.test_plan_id,
        security_test_plan_id=security_test_plan_id,
        owner_id=user.id,
        title=title.strip(),
        target_environment=target_environment,
        status="generated",
        readiness_result=readiness.status.value,
        deployment_gate_result=gate_result.status.value,
        code_review_gate_result=code_review.gate_result,
        security_test_plan_gate_result=stp.plan_gate_result,
        diff_hash=diff_hash,
        diff_summary_json=json.dumps(diff_summary_dict),
        deployment_focus_json=json.dumps(dep_focus_dict),
        output_json=agent_result.output.model_dump_json(),
        llm_provider=provider_name,
        llm_model=model_name,
        prompt_version=agent_result.prompt_version,
    )
    db.add(artifact)
    await db.flush()
    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=stp.project_id,
        entity_type="deployment_readiness",
        entity_id=artifact.id,
        action="created",
        metadata_json=json.dumps({
            "title": artifact.title,
            "target_environment": target_environment,
            "security_test_plan_id": security_test_plan_id,
            "code_review_id": stp.code_review_id,
            "readiness_result": readiness.status.value,
            "deployment_gate_result": gate_result.status.value,
            "code_review_gate_result": code_review.gate_result,
            "security_test_plan_gate_result": stp.plan_gate_result,
            "diff_hash": diff_hash,
            "prompt_version": agent_result.prompt_version,
            "llm_provider": provider_name,
            "llm_model": model_name,
            "file_count": diff_summary.file_count,
        }),
    ))
    await db.commit()
    await db.refresh(artifact)
    return artifact


async def list_deployment_readiness(
    db: AsyncSession, project_id: str, user: User
) -> list[DeploymentReadinessArtifact]:
    """List deployment readiness artifacts for a project owned by user."""
    project = await _get_project_for_user(db, project_id, user)
    if project is None:
        return []

    result = await db.execute(
        select(DeploymentReadinessArtifact)
        .where(DeploymentReadinessArtifact.project_id == project_id)
        .order_by(DeploymentReadinessArtifact.created_at.desc())
    )
    return list(result.scalars().all())


async def approve_deployment_readiness(
    db: AsyncSession, artifact_id: str, user: User
) -> DeploymentReadinessArtifact | None:
    """Approve a generated deployment readiness artifact."""
    artifact = await get_deployment_readiness_for_user(db, artifact_id, user)
    if artifact is None:
        return None

    if artifact.status != "generated":
        raise ValueError(f"Cannot approve artifact with status '{artifact.status}'")

    if artifact.readiness_result not in (
        DeploymentReadinessStatus.ready_for_release_preparation.value,
        DeploymentReadinessStatus.conditional_ready.value,
    ):
        raise ValueError(f"Cannot approve artifact with readiness '{artifact.readiness_result}'")

    if artifact.deployment_gate_result != "ready":
        raise ValueError(f"Cannot approve artifact with gate result '{artifact.deployment_gate_result}'")

    artifact.status = "approved"
    artifact.approved_at = datetime.now(timezone.utc)
    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=artifact.project_id,
        entity_type="deployment_readiness",
        entity_id=artifact.id,
        action="approved",
        metadata_json=json.dumps({
            "title": artifact.title,
            "target_environment": artifact.target_environment,
            "security_test_plan_id": artifact.security_test_plan_id,
            "readiness_result": artifact.readiness_result,
            "deployment_gate_result": artifact.deployment_gate_result,
        }),
    ))
    await db.commit()
    await db.refresh(artifact)
    return artifact


async def reject_deployment_readiness(
    db: AsyncSession, artifact_id: str, user: User
) -> DeploymentReadinessArtifact | None:
    """Reject a generated deployment readiness artifact."""
    artifact = await get_deployment_readiness_for_user(db, artifact_id, user)
    if artifact is None:
        return None

    if artifact.status != "generated":
        raise ValueError(f"Cannot reject artifact with status '{artifact.status}'")

    artifact.status = "rejected"
    artifact.rejected_at = datetime.now(timezone.utc)
    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=artifact.project_id,
        entity_type="deployment_readiness",
        entity_id=artifact.id,
        action="rejected",
        metadata_json=json.dumps({
            "title": artifact.title,
            "target_environment": artifact.target_environment,
            "security_test_plan_id": artifact.security_test_plan_id,
        }),
    ))
    await db.commit()
    await db.refresh(artifact)
    return artifact
