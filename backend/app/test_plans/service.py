"""Test plan artifact business logic."""

import hashlib
import json
from dataclasses import asdict
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.test_agent import TestLLMProvider, run_test_agent
from app.agents.test_agent_prompts import TEST_AGENT_PROMPT_VERSION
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
    TestPlanArtifact,
    User,
)
from app.test_plans.coverage_focus import compute_coverage_focus
from app.test_plans.readiness import ReadinessStatus, evaluate_test_readiness


async def _get_project_for_user(
    db: AsyncSession, project_id: str, user: User
) -> Project | None:
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


async def _get_code_review_for_user(
    db: AsyncSession, review_id: str, user: User
) -> CodeReviewArtifact | None:
    """Return a code review only if its project is owned by user."""
    result = await db.execute(
        select(CodeReviewArtifact)
        .join(Project, CodeReviewArtifact.project_id == Project.id)
        .where(CodeReviewArtifact.id == review_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


async def get_plan_for_user(
    db: AsyncSession, plan_id: str, user: User
) -> TestPlanArtifact | None:
    """Return a test plan only if its project is owned by user."""
    result = await db.execute(
        select(TestPlanArtifact)
        .join(Project, TestPlanArtifact.project_id == Project.id)
        .where(TestPlanArtifact.id == plan_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


async def generate_test_plan(
    db: AsyncSession,
    review_id: str,
    title: str,
    diff_text: str,
    user: User,
    provider: TestLLMProvider,
    provider_name: str,
    model_name: str,
) -> TestPlanArtifact | None:
    """Generate a test plan from an approved code review and diff.

    Returns None if code review not found/not owned.
    Raises ValueError for invalid preconditions.
    """
    code_review = await _get_code_review_for_user(db, review_id, user)
    if code_review is None:
        return None

    # Parse diff
    max_chars = settings.test_agent_max_diff_chars
    try:
        parsed_diff = parse_unified_diff(diff_text, max_chars=max_chars)
    except DiffParseError as e:
        raise ValueError(f"Invalid diff: {e.message}")

    diff_summary = summarize_parsed_diff(parsed_diff)
    diff_summary_dict = asdict(diff_summary)

    # Compute diff hash
    diff_hash = hashlib.sha256(diff_text.encode()).hexdigest()

    # Load development plan
    dev_plan = None
    if code_review.development_plan_id:
        dp_result = await db.execute(
            select(DevelopmentPlanArtifact).where(
                DevelopmentPlanArtifact.id == code_review.development_plan_id
            )
        )
        dev_plan = dp_result.scalar_one_or_none()

    # Load related artifacts for readiness check
    planning_draft_status = None
    design_artifact_status = None
    security_review_status = None

    if code_review.planning_draft_id:
        p_result = await db.execute(
            select(PlanningDraft).where(PlanningDraft.id == code_review.planning_draft_id)
        )
        planning_draft = p_result.scalar_one_or_none()
        if planning_draft:
            planning_draft_status = planning_draft.status

    if code_review.design_artifact_id:
        d_result = await db.execute(
            select(DesignArtifact).where(DesignArtifact.id == code_review.design_artifact_id)
        )
        design_artifact = d_result.scalar_one_or_none()
        if design_artifact:
            design_artifact_status = design_artifact.status

    if code_review.security_review_id:
        sr_result = await db.execute(
            select(SecurityReviewArtifact).where(
                SecurityReviewArtifact.id == code_review.security_review_id
            )
        )
        security_review = sr_result.scalar_one_or_none()
        if security_review:
            security_review_status = security_review.status

    # Evaluate readiness deterministically
    readiness = evaluate_test_readiness(
        code_review_status=code_review.status,
        code_review_gate_result=code_review.gate_result,
        code_review_diff_hash=code_review.diff_hash,
        submitted_diff_hash=diff_hash,
        dev_plan_status=dev_plan.status if dev_plan else "not_found",
        planning_draft_status=planning_draft_status,
        design_artifact_status=design_artifact_status,
        security_review_status=security_review_status,
    )

    # If blocked, store failed artifact
    if readiness.status == ReadinessStatus.blocked:
        plan = TestPlanArtifact(
            project_id=code_review.project_id,
            code_review_id=review_id,
            development_plan_id=code_review.development_plan_id,
            planning_draft_id=code_review.planning_draft_id,
            design_artifact_id=code_review.design_artifact_id,
            security_review_id=code_review.security_review_id,
            owner_id=user.id,
            title=title.strip(),
            status="failed",
            readiness_result=readiness.status.value,
            code_review_gate_result=code_review.gate_result,
            diff_hash=diff_hash,
            diff_summary_json=json.dumps(diff_summary_dict),
            error_message=readiness.reason,
            llm_provider=provider_name,
            llm_model=model_name,
            prompt_version=TEST_AGENT_PROMPT_VERSION,
        )
        db.add(plan)
        await db.flush()
        db.add(AuditLog(
            actor_user_id=user.id,
            project_id=code_review.project_id,
            entity_type="test_plan",
            entity_id=plan.id,
            action="failed",
            metadata_json=json.dumps({
                "title": plan.title,
                "code_review_id": review_id,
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

    if code_review.planning_draft_id:
        p_result = await db.execute(
            select(PlanningDraft).where(PlanningDraft.id == code_review.planning_draft_id)
        )
        planning_draft = p_result.scalar_one_or_none()
        if planning_draft and planning_draft.output_json:
            planning_output = json.loads(planning_draft.output_json)

    if code_review.design_artifact_id:
        d_result = await db.execute(
            select(DesignArtifact).where(DesignArtifact.id == code_review.design_artifact_id)
        )
        design_artifact = d_result.scalar_one_or_none()
        if design_artifact and design_artifact.output_json:
            design_output = json.loads(design_artifact.output_json)

    if code_review.security_review_id:
        sr_result = await db.execute(
            select(SecurityReviewArtifact).where(
                SecurityReviewArtifact.id == code_review.security_review_id
            )
        )
        security_review = sr_result.scalar_one_or_none()
        if security_review and security_review.output_json:
            security_review_output = json.loads(security_review.output_json)

    # Get project context
    project = await _get_project_for_user(db, code_review.project_id, user)

    # Compute coverage focus heuristic
    _coverage_focus = compute_coverage_focus(parsed_diff)

    # Run LLM agent
    agent_result = await run_test_agent(
        provider=provider,
        project_name=project.name if project else "Unknown",
        project_description=project.description if project else None,
        planning_output=planning_output,
        design_output=design_output,
        security_review_output=security_review_output,
        development_plan_output=dev_plan_output,
        code_review_output=code_review_output,
        diff_summary=diff_summary_dict,
        diff_text_for_review=diff_text,
    )

    # Store diff text only if config allows
    store_diff = getattr(settings, "code_review_store_diff_text", False)

    if agent_result.success and agent_result.output:
        plan = TestPlanArtifact(
            project_id=code_review.project_id,
            code_review_id=review_id,
            development_plan_id=code_review.development_plan_id,
            planning_draft_id=code_review.planning_draft_id,
            design_artifact_id=code_review.design_artifact_id,
            security_review_id=code_review.security_review_id,
            owner_id=user.id,
            title=title.strip(),
            status="generated",
            readiness_result=readiness.status.value,
            code_review_gate_result=code_review.gate_result,
            diff_hash=diff_hash,
            diff_summary_json=json.dumps(diff_summary_dict),
            diff_text=diff_text if store_diff else None,
            output_json=json.dumps(agent_result.output.model_dump()),
            llm_provider=provider_name,
            llm_model=model_name,
            prompt_version=agent_result.prompt_version,
        )
    else:
        plan = TestPlanArtifact(
            project_id=code_review.project_id,
            code_review_id=review_id,
            development_plan_id=code_review.development_plan_id,
            planning_draft_id=code_review.planning_draft_id,
            design_artifact_id=code_review.design_artifact_id,
            security_review_id=code_review.security_review_id,
            owner_id=user.id,
            title=title.strip(),
            status="failed",
            readiness_result=readiness.status.value,
            code_review_gate_result=code_review.gate_result,
            diff_hash=diff_hash,
            diff_summary_json=json.dumps(diff_summary_dict),
            error_message=agent_result.error_message or "Unknown error",
            llm_provider=provider_name,
            llm_model=model_name,
            prompt_version=agent_result.prompt_version,
        )

    db.add(plan)
    await db.flush()

    action = "created" if plan.status == "generated" else "failed"
    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=code_review.project_id,
        entity_type="test_plan",
        entity_id=plan.id,
        action=action,
        metadata_json=json.dumps({
            "title": plan.title,
            "code_review_id": review_id,
            "development_plan_id": code_review.development_plan_id,
            "planning_draft_id": code_review.planning_draft_id,
            "design_artifact_id": code_review.design_artifact_id,
            "security_review_id": code_review.security_review_id,
            "prompt_version": plan.prompt_version,
            "llm_provider": plan.llm_provider,
            "llm_model": plan.llm_model,
            "readiness_result": plan.readiness_result,
            "code_review_gate_result": plan.code_review_gate_result,
            "diff_hash": diff_hash,
            "file_count": diff_summary.file_count,
        }),
    ))
    await db.commit()
    await db.refresh(plan)
    return plan


async def list_test_plans(
    db: AsyncSession, project_id: str, user: User
) -> list[TestPlanArtifact] | None:
    """List test plans for a project owned by user."""
    project = await _get_project_for_user(db, project_id, user)
    if project is None:
        return None
    result = await db.execute(
        select(TestPlanArtifact)
        .where(TestPlanArtifact.project_id == project_id)
        .order_by(TestPlanArtifact.created_at.desc())
    )
    return list(result.scalars().all())


async def approve_plan(
    db: AsyncSession, plan: TestPlanArtifact, user: User
) -> TestPlanArtifact:
    """Approve a generated test plan."""
    plan.status = "approved"
    plan.approved_at = datetime.now(timezone.utc)

    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=plan.project_id,
        entity_type="test_plan",
        entity_id=plan.id,
        action="approved",
        metadata_json=json.dumps({
            "title": plan.title,
            "readiness_result": plan.readiness_result,
            "code_review_gate_result": plan.code_review_gate_result,
            "diff_hash": plan.diff_hash,
        }),
    ))
    await db.commit()
    await db.refresh(plan)
    return plan


async def reject_plan(
    db: AsyncSession, plan: TestPlanArtifact, user: User
) -> TestPlanArtifact:
    """Reject a generated test plan."""
    plan.status = "rejected"
    plan.rejected_at = datetime.now(timezone.utc)

    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=plan.project_id,
        entity_type="test_plan",
        entity_id=plan.id,
        action="rejected",
        metadata_json=json.dumps({"title": plan.title}),
    ))
    await db.commit()
    await db.refresh(plan)
    return plan
