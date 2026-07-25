"""Code review artifact business logic."""

import hashlib
import json
from dataclasses import asdict
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.code_review_agent import CodeReviewLLMProvider, run_code_review_agent
from app.agents.code_review_prompts import CODE_REVIEW_PROMPT_VERSION
from app.code_reviews.diff_parser import (
    DiffParseError,
    parse_unified_diff,
    summarize_parsed_diff,
)
from app.code_reviews.diff_safety import scan_diff_for_sensitive_patterns
from app.code_reviews.gate import evaluate_code_review_gate
from app.config import settings
from app.models import (
    AuditLog,
    CodeReviewArtifact,
    DesignArtifact,
    DevelopmentPlanArtifact,
    PlanningDraft,
    Project,
    SecurityReviewArtifact,
    User,
)


async def _get_project_for_user(
    db: AsyncSession, project_id: str, user: User
) -> Project | None:
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


async def _get_dev_plan_for_user(
    db: AsyncSession, plan_id: str, user: User
) -> DevelopmentPlanArtifact | None:
    """Return a development plan only if its project is owned by user."""
    result = await db.execute(
        select(DevelopmentPlanArtifact)
        .join(Project, DevelopmentPlanArtifact.project_id == Project.id)
        .where(DevelopmentPlanArtifact.id == plan_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


async def get_review_for_user(
    db: AsyncSession, review_id: str, user: User
) -> CodeReviewArtifact | None:
    """Return a code review only if its project is owned by user."""
    result = await db.execute(
        select(CodeReviewArtifact)
        .join(Project, CodeReviewArtifact.project_id == Project.id)
        .where(CodeReviewArtifact.id == review_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


async def generate_code_review(
    db: AsyncSession,
    plan_id: str,
    title: str,
    diff_text: str,
    user: User,
    provider: CodeReviewLLMProvider,
    provider_name: str,
    model_name: str,
) -> CodeReviewArtifact | None:
    """Generate a code review from an approved development plan and diff.

    Returns None if development plan not found/not owned.
    Raises ValueError for invalid preconditions.
    """
    dev_plan = await _get_dev_plan_for_user(db, plan_id, user)
    if dev_plan is None:
        return None

    if dev_plan.status != "approved":
        raise ValueError(
            f"Development plan must be approved to generate a code review. "
            f"Current status: '{dev_plan.status}'"
        )

    # Parse diff
    max_chars = getattr(settings, "code_review_max_diff_chars", 60000)
    try:
        parsed_diff = parse_unified_diff(diff_text, max_chars=max_chars)
    except DiffParseError as e:
        raise ValueError(f"Invalid diff: {e.message}")

    diff_summary = summarize_parsed_diff(parsed_diff)
    diff_summary_dict = asdict(diff_summary)

    # Diff safety precheck
    safety_result = scan_diff_for_sensitive_patterns(diff_text)
    if not safety_result.is_safe:
        # Block — do not call LLM, do not store raw diff
        diff_hash = hashlib.sha256(diff_text.encode()).hexdigest()
        review = CodeReviewArtifact(
            project_id=dev_plan.project_id,
            development_plan_id=plan_id,
            planning_draft_id=dev_plan.planning_draft_id,
            design_artifact_id=dev_plan.design_artifact_id,
            security_review_id=dev_plan.security_review_id,
            owner_id=user.id,
            title=title.strip(),
            status="failed",
            gate_result="blocked",
            max_severity="blocker",
            diff_hash=diff_hash,
            diff_summary_json=json.dumps(diff_summary_dict),
            error_message="Diff blocked: likely sensitive content detected. "
                          "Remove secrets before submitting for review.",
            llm_provider=provider_name,
            llm_model=model_name,
            prompt_version=CODE_REVIEW_PROMPT_VERSION,
        )
        db.add(review)
        await db.flush()
        db.add(AuditLog(
            actor_user_id=user.id,
            project_id=dev_plan.project_id,
            entity_type="code_review",
            entity_id=review.id,
            action="blocked",
            metadata_json=json.dumps({
                "title": review.title,
                "development_plan_id": plan_id,
                "diff_hash": diff_hash,
                "file_count": diff_summary.file_count,
                "safety_findings_count": len(safety_result.findings),
                "safety_categories": [f.category for f in safety_result.findings],
            }),
        ))
        await db.commit()
        await db.refresh(review)
        return review

    # Compute diff hash
    diff_hash = hashlib.sha256(diff_text.encode()).hexdigest()

    # Load related artifacts
    planning_output = {}
    design_output = {}
    security_review_output = {}
    dev_plan_output = json.loads(dev_plan.output_json) if dev_plan.output_json else {}

    if dev_plan.planning_draft_id:
        planning_result = await db.execute(
            select(PlanningDraft).where(PlanningDraft.id == dev_plan.planning_draft_id)
        )
        planning_draft = planning_result.scalar_one_or_none()
        if planning_draft and planning_draft.output_json:
            planning_output = json.loads(planning_draft.output_json)

    if dev_plan.design_artifact_id:
        design_result = await db.execute(
            select(DesignArtifact).where(DesignArtifact.id == dev_plan.design_artifact_id)
        )
        design_artifact = design_result.scalar_one_or_none()
        if design_artifact and design_artifact.output_json:
            design_output = json.loads(design_artifact.output_json)

    if dev_plan.security_review_id:
        sr_result = await db.execute(
            select(SecurityReviewArtifact).where(
                SecurityReviewArtifact.id == dev_plan.security_review_id
            )
        )
        security_review = sr_result.scalar_one_or_none()
        if security_review and security_review.output_json:
            security_review_output = json.loads(security_review.output_json)

    # Get project context
    project = await _get_project_for_user(db, dev_plan.project_id, user)

    # Build diff text for review (only changed lines and context)
    diff_text_for_review = diff_text

    agent_result = await run_code_review_agent(
        provider=provider,
        project_name=project.name if project else "Unknown",
        project_description=project.description if project else None,
        planning_output=planning_output,
        design_output=design_output,
        security_review_output=security_review_output,
        development_plan_output=dev_plan_output,
        diff_summary=diff_summary_dict,
        diff_text_for_review=diff_text_for_review,
    )

    # Store diff text only if config allows
    store_diff = getattr(settings, "code_review_store_diff_text", False)

    if agent_result.success and agent_result.output:
        gate_result = evaluate_code_review_gate(agent_result.output)
        review = CodeReviewArtifact(
            project_id=dev_plan.project_id,
            development_plan_id=plan_id,
            planning_draft_id=dev_plan.planning_draft_id,
            design_artifact_id=dev_plan.design_artifact_id,
            security_review_id=dev_plan.security_review_id,
            owner_id=user.id,
            title=title.strip(),
            status="generated",
            gate_result=gate_result.gate.value,
            max_severity=gate_result.max_severity.value,
            diff_hash=diff_hash,
            diff_summary_json=json.dumps(diff_summary_dict),
            diff_text=diff_text if store_diff else None,
            output_json=json.dumps(agent_result.output.model_dump()),
            llm_provider=provider_name,
            llm_model=model_name,
            prompt_version=agent_result.prompt_version,
        )
    else:
        review = CodeReviewArtifact(
            project_id=dev_plan.project_id,
            development_plan_id=plan_id,
            planning_draft_id=dev_plan.planning_draft_id,
            design_artifact_id=dev_plan.design_artifact_id,
            security_review_id=dev_plan.security_review_id,
            owner_id=user.id,
            title=title.strip(),
            status="failed",
            diff_hash=diff_hash,
            diff_summary_json=json.dumps(diff_summary_dict),
            error_message=agent_result.error_message or "Unknown error",
            llm_provider=provider_name,
            llm_model=model_name,
            prompt_version=agent_result.prompt_version,
        )

    db.add(review)
    await db.flush()

    action = "created" if review.status == "generated" else "failed"
    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=dev_plan.project_id,
        entity_type="code_review",
        entity_id=review.id,
        action=action,
        metadata_json=json.dumps({
            "title": review.title,
            "development_plan_id": plan_id,
            "planning_draft_id": dev_plan.planning_draft_id,
            "design_artifact_id": dev_plan.design_artifact_id,
            "security_review_id": dev_plan.security_review_id,
            "prompt_version": review.prompt_version,
            "llm_provider": review.llm_provider,
            "llm_model": review.llm_model,
            "gate_result": review.gate_result,
            "max_severity": review.max_severity,
            "diff_hash": diff_hash,
            "file_count": diff_summary.file_count,
        }),
    ))
    await db.commit()
    await db.refresh(review)
    return review


async def list_code_reviews(
    db: AsyncSession, project_id: str, user: User
) -> list[CodeReviewArtifact] | None:
    """List code reviews for a project owned by user."""
    project = await _get_project_for_user(db, project_id, user)
    if project is None:
        return None
    result = await db.execute(
        select(CodeReviewArtifact)
        .where(CodeReviewArtifact.project_id == project_id)
        .order_by(CodeReviewArtifact.created_at.desc())
    )
    return list(result.scalars().all())


async def approve_review(
    db: AsyncSession, review: CodeReviewArtifact, user: User
) -> CodeReviewArtifact:
    """Approve a generated code review."""
    review.status = "approved"
    review.approved_at = datetime.now(timezone.utc)

    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=review.project_id,
        entity_type="code_review",
        entity_id=review.id,
        action="approved",
        metadata_json=json.dumps({
            "title": review.title,
            "gate_result": review.gate_result,
            "max_severity": review.max_severity,
            "diff_hash": review.diff_hash,
        }),
    ))
    await db.commit()
    await db.refresh(review)
    return review


async def reject_review(
    db: AsyncSession, review: CodeReviewArtifact, user: User
) -> CodeReviewArtifact:
    """Reject a generated code review."""
    review.status = "rejected"
    review.rejected_at = datetime.now(timezone.utc)

    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=review.project_id,
        entity_type="code_review",
        entity_id=review.id,
        action="rejected",
        metadata_json=json.dumps({"title": review.title}),
    ))
    await db.commit()
    await db.refresh(review)
    return review
