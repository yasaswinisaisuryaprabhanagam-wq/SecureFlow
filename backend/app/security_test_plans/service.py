"""Security test plan artifact business logic."""

import hashlib
import json
from dataclasses import asdict
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.security_test_agent import SecurityTestLLMProvider, run_security_test_agent
from app.agents.security_test_prompts import SECURITY_TEST_AGENT_PROMPT_VERSION
from app.code_reviews.diff_parser import (
    DiffParseError,
    parse_unified_diff,
    summarize_parsed_diff,
)
from app.config import settings
from app.models import (
    AuditLog,
    CodeReviewArtifact,
    DesignArtifact,
    DevelopmentPlanArtifact,
    PlanningDraft,
    Project,
    SecurityReviewArtifact,
    SecurityTestPlanArtifact,
    TestPlanArtifact,
    User,
)
from app.security_test_plans.gate import evaluate_security_test_plan_gate
from app.security_test_plans.readiness import (
    SecurityTestReadinessStatus,
    evaluate_security_test_readiness,
)
from app.security_test_plans.security_focus import build_security_test_focus


async def _get_project_for_user(
    db: AsyncSession, project_id: str, user: User
) -> Project | None:
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


async def _get_test_plan_for_user(
    db: AsyncSession, plan_id: str, user: User
) -> TestPlanArtifact | None:
    """Return a test plan only if its project is owned by user."""
    result = await db.execute(
        select(TestPlanArtifact)
        .join(Project, TestPlanArtifact.project_id == Project.id)
        .where(TestPlanArtifact.id == plan_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


async def get_security_test_plan_for_user(
    db: AsyncSession, plan_id: str, user: User
) -> SecurityTestPlanArtifact | None:
    """Return a security test plan only if its project is owned by user."""
    result = await db.execute(
        select(SecurityTestPlanArtifact)
        .join(Project, SecurityTestPlanArtifact.project_id == Project.id)
        .where(SecurityTestPlanArtifact.id == plan_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


async def generate_security_test_plan(
    db: AsyncSession,
    test_plan_id: str,
    title: str,
    diff_text: str,
    user: User,
    provider: SecurityTestLLMProvider,
    provider_name: str,
    model_name: str,
) -> SecurityTestPlanArtifact | None:
    """Generate a security test plan from an approved test plan and diff.

    Returns None if test plan not found/not owned.
    Raises ValueError for invalid preconditions.
    """
    test_plan = await _get_test_plan_for_user(db, test_plan_id, user)
    if test_plan is None:
        return None

    # Validate test plan is approved
    if test_plan.status != "approved":
        raise ValueError("Test plan must be approved")

    # Load the related code review
    cr_result = await db.execute(
        select(CodeReviewArtifact).where(
            CodeReviewArtifact.id == test_plan.code_review_id
        )
    )
    code_review = cr_result.scalar_one_or_none()
    if code_review is None:
        raise ValueError("Related code review not found")

    # Parse diff
    max_chars = settings.security_test_agent_max_diff_chars
    try:
        parsed_diff = parse_unified_diff(diff_text, max_chars=max_chars)
    except DiffParseError as e:
        raise ValueError(f"Invalid diff: {e.message}")

    diff_summary = summarize_parsed_diff(parsed_diff)
    diff_summary_dict = asdict(diff_summary)

    # Compute diff hash
    diff_hash = hashlib.sha256(diff_text.encode()).hexdigest()

    # Build security focus
    security_focus = build_security_test_focus(parsed_diff)
    security_focus_dict = asdict(security_focus)

    # Load related artifacts for readiness check
    dev_plan = None
    if test_plan.development_plan_id:
        dp_result = await db.execute(
            select(DevelopmentPlanArtifact).where(
                DevelopmentPlanArtifact.id == test_plan.development_plan_id
            )
        )
        dev_plan = dp_result.scalar_one_or_none()

    planning_draft_status = None
    design_artifact_status = None
    security_review_status = None

    if test_plan.planning_draft_id:
        p_result = await db.execute(
            select(PlanningDraft).where(PlanningDraft.id == test_plan.planning_draft_id)
        )
        pd = p_result.scalar_one_or_none()
        if pd:
            planning_draft_status = pd.status

    if test_plan.design_artifact_id:
        d_result = await db.execute(
            select(DesignArtifact).where(DesignArtifact.id == test_plan.design_artifact_id)
        )
        da = d_result.scalar_one_or_none()
        if da:
            design_artifact_status = da.status

    if test_plan.security_review_id:
        sr_result = await db.execute(
            select(SecurityReviewArtifact).where(
                SecurityReviewArtifact.id == test_plan.security_review_id
            )
        )
        sr = sr_result.scalar_one_or_none()
        if sr:
            security_review_status = sr.status

    # Evaluate readiness deterministically
    readiness = evaluate_security_test_readiness(
        planning_draft_status=planning_draft_status,
        design_artifact_status=design_artifact_status,
        security_review_status=security_review_status,
        development_plan_status=dev_plan.status if dev_plan else None,
        code_review_status=code_review.status,
        code_review_gate_result=code_review.gate_result,
        test_plan_status=test_plan.status,
        test_plan_diff_hash=test_plan.diff_hash,
        code_review_diff_hash=code_review.diff_hash,
        submitted_diff_hash=diff_hash,
    )

    # If blocked, store failed artifact
    if not readiness.allows_generation:
        plan = SecurityTestPlanArtifact(
            project_id=test_plan.project_id,
            planning_draft_id=test_plan.planning_draft_id,
            design_artifact_id=test_plan.design_artifact_id,
            security_review_id=test_plan.security_review_id,
            development_plan_id=test_plan.development_plan_id,
            code_review_id=test_plan.code_review_id,
            test_plan_id=test_plan_id,
            owner_id=user.id,
            title=title.strip(),
            status="failed",
            readiness_result=readiness.status.value,
            code_review_gate_result=code_review.gate_result,
            diff_hash=diff_hash,
            diff_summary_json=json.dumps(diff_summary_dict),
            security_focus_json=json.dumps(security_focus_dict),
            error_message=readiness.reason,
            llm_provider=provider_name,
            llm_model=model_name,
            prompt_version=SECURITY_TEST_AGENT_PROMPT_VERSION,
        )
        db.add(plan)
        await db.flush()
        db.add(AuditLog(
            actor_user_id=user.id,
            project_id=test_plan.project_id,
            entity_type="security_test_plan",
            entity_id=plan.id,
            action="failed",
            metadata_json=json.dumps({
                "title": plan.title,
                "test_plan_id": test_plan_id,
                "code_review_id": test_plan.code_review_id,
                "readiness_result": readiness.status.value,
                "blockers": readiness.blockers,
                "diff_hash": diff_hash,
            }),
        ))
        await db.commit()
        await db.refresh(plan)
        return plan

    # Load all artifact outputs for LLM context
    planning_output = {}
    design_output = {}
    security_review_output = {}
    dev_plan_output = json.loads(dev_plan.output_json) if dev_plan and dev_plan.output_json else {}
    code_review_output = json.loads(code_review.output_json) if code_review.output_json else {}
    test_plan_output = json.loads(test_plan.output_json) if test_plan.output_json else {}

    if test_plan.planning_draft_id:
        p_result = await db.execute(
            select(PlanningDraft).where(PlanningDraft.id == test_plan.planning_draft_id)
        )
        pd = p_result.scalar_one_or_none()
        if pd and pd.output_json:
            planning_output = json.loads(pd.output_json)

    if test_plan.design_artifact_id:
        d_result = await db.execute(
            select(DesignArtifact).where(DesignArtifact.id == test_plan.design_artifact_id)
        )
        da = d_result.scalar_one_or_none()
        if da and da.output_json:
            design_output = json.loads(da.output_json)

    if test_plan.security_review_id:
        sr_result = await db.execute(
            select(SecurityReviewArtifact).where(
                SecurityReviewArtifact.id == test_plan.security_review_id
            )
        )
        sr = sr_result.scalar_one_or_none()
        if sr and sr.output_json:
            security_review_output = json.loads(sr.output_json)

    # Get project info
    project = await db.execute(
        select(Project).where(Project.id == test_plan.project_id)
    )
    proj = project.scalar_one_or_none()

    # Call LLM
    agent_result = await run_security_test_agent(
        provider=provider,
        project_name=proj.name if proj else "Unknown",
        project_description=proj.description if proj else None,
        planning_output=planning_output,
        design_output=design_output,
        security_review_output=security_review_output,
        development_plan_output=dev_plan_output,
        code_review_output=code_review_output,
        test_plan_output=test_plan_output,
        diff_summary=diff_summary_dict,
        security_focus=security_focus_dict,
    )

    if not agent_result.success:
        plan = SecurityTestPlanArtifact(
            project_id=test_plan.project_id,
            planning_draft_id=test_plan.planning_draft_id,
            design_artifact_id=test_plan.design_artifact_id,
            security_review_id=test_plan.security_review_id,
            development_plan_id=test_plan.development_plan_id,
            code_review_id=test_plan.code_review_id,
            test_plan_id=test_plan_id,
            owner_id=user.id,
            title=title.strip(),
            status="failed",
            readiness_result=readiness.status.value,
            code_review_gate_result=code_review.gate_result,
            diff_hash=diff_hash,
            diff_summary_json=json.dumps(diff_summary_dict),
            security_focus_json=json.dumps(security_focus_dict),
            error_message=agent_result.error_message,
            llm_provider=provider_name,
            llm_model=model_name,
            prompt_version=agent_result.prompt_version,
        )
        db.add(plan)
        await db.flush()
        db.add(AuditLog(
            actor_user_id=user.id,
            project_id=test_plan.project_id,
            entity_type="security_test_plan",
            entity_id=plan.id,
            action="failed",
            metadata_json=json.dumps({
                "title": plan.title,
                "test_plan_id": test_plan_id,
                "code_review_id": test_plan.code_review_id,
                "error": agent_result.error_message,
                "diff_hash": diff_hash,
            }),
        ))
        await db.commit()
        await db.refresh(plan)
        return plan

    # Compute gate deterministically
    gate_result = evaluate_security_test_plan_gate(agent_result.output)

    # Save successful artifact
    plan = SecurityTestPlanArtifact(
        project_id=test_plan.project_id,
        planning_draft_id=test_plan.planning_draft_id,
        design_artifact_id=test_plan.design_artifact_id,
        security_review_id=test_plan.security_review_id,
        development_plan_id=test_plan.development_plan_id,
        code_review_id=test_plan.code_review_id,
        test_plan_id=test_plan_id,
        owner_id=user.id,
        title=title.strip(),
        status="generated",
        readiness_result=readiness.status.value,
        plan_gate_result=gate_result.status.value,
        code_review_gate_result=code_review.gate_result,
        diff_hash=diff_hash,
        diff_summary_json=json.dumps(diff_summary_dict),
        security_focus_json=json.dumps(security_focus_dict),
        output_json=agent_result.output.model_dump_json(),
        llm_provider=provider_name,
        llm_model=model_name,
        prompt_version=agent_result.prompt_version,
    )
    db.add(plan)
    await db.flush()
    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=test_plan.project_id,
        entity_type="security_test_plan",
        entity_id=plan.id,
        action="created",
        metadata_json=json.dumps({
            "title": plan.title,
            "test_plan_id": test_plan_id,
            "code_review_id": test_plan.code_review_id,
            "readiness_result": readiness.status.value,
            "plan_gate_result": gate_result.status.value,
            "code_review_gate_result": code_review.gate_result,
            "diff_hash": diff_hash,
            "prompt_version": agent_result.prompt_version,
            "llm_provider": provider_name,
            "llm_model": model_name,
            "file_count": diff_summary.file_count,
        }),
    ))
    await db.commit()
    await db.refresh(plan)
    return plan


async def list_security_test_plans(
    db: AsyncSession, project_id: str, user: User
) -> list[SecurityTestPlanArtifact]:
    """List security test plans for a project owned by user."""
    project = await _get_project_for_user(db, project_id, user)
    if project is None:
        return []

    result = await db.execute(
        select(SecurityTestPlanArtifact)
        .where(SecurityTestPlanArtifact.project_id == project_id)
        .order_by(SecurityTestPlanArtifact.created_at.desc())
    )
    return list(result.scalars().all())


async def approve_security_test_plan(
    db: AsyncSession, plan_id: str, user: User
) -> SecurityTestPlanArtifact | None:
    """Approve a generated security test plan."""
    plan = await get_security_test_plan_for_user(db, plan_id, user)
    if plan is None:
        return None

    if plan.status != "generated":
        raise ValueError(f"Cannot approve plan with status '{plan.status}'")

    if plan.readiness_result not in (
        SecurityTestReadinessStatus.ready_for_security_test_authoring.value,
        SecurityTestReadinessStatus.conditional_ready.value,
    ):
        raise ValueError(f"Cannot approve plan with readiness '{plan.readiness_result}'")

    if plan.plan_gate_result != "ready":
        raise ValueError(f"Cannot approve plan with gate result '{plan.plan_gate_result}'")

    plan.status = "approved"
    plan.approved_at = datetime.now(timezone.utc)
    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=plan.project_id,
        entity_type="security_test_plan",
        entity_id=plan.id,
        action="approved",
        metadata_json=json.dumps({
            "title": plan.title,
            "test_plan_id": plan.test_plan_id,
            "readiness_result": plan.readiness_result,
            "plan_gate_result": plan.plan_gate_result,
        }),
    ))
    await db.commit()
    await db.refresh(plan)
    return plan


async def reject_security_test_plan(
    db: AsyncSession, plan_id: str, user: User
) -> SecurityTestPlanArtifact | None:
    """Reject a generated security test plan."""
    plan = await get_security_test_plan_for_user(db, plan_id, user)
    if plan is None:
        return None

    if plan.status != "generated":
        raise ValueError(f"Cannot reject plan with status '{plan.status}'")

    plan.status = "rejected"
    plan.rejected_at = datetime.now(timezone.utc)
    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=plan.project_id,
        entity_type="security_test_plan",
        entity_id=plan.id,
        action="rejected",
        metadata_json=json.dumps({
            "title": plan.title,
            "test_plan_id": plan.test_plan_id,
        }),
    ))
    await db.commit()
    await db.refresh(plan)
    return plan
