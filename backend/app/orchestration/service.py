"""Orchestration snapshot business logic.

Builds deterministic state, optionally calls LLM for guidance,
saves Orchestration Snapshot, and creates audit logs.
Does not modify specialist artifacts. Does not approve/reject anything.
"""

import json
from dataclasses import asdict
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.orchestrator_parser import (
    OrchestratorAgentParseError,
    get_fallback_guidance,
    parse_orchestrator_agent_output,
)
from app.agents.orchestrator_prompts import (
    ORCHESTRATOR_AGENT_PROMPT_VERSION,
    build_orchestrator_system_prompt,
    build_orchestrator_user_prompt,
)
from app.config import settings
from app.models import AuditLog, OrchestrationSnapshot, Project, User
from app.orchestration.actions import build_orchestration_actions
from app.orchestration.chain import build_project_artifact_chain
from app.orchestration.gate import evaluate_orchestration_gate
from app.orchestration.state import evaluate_project_sdlc_state


async def _get_project_for_user(
    db: AsyncSession, project_id: str, user: User,
) -> Project | None:
    result = await db.execute(
        select(Project).where(
            Project.id == project_id, Project.owner_id == user.id
        )
    )
    return result.scalar_one_or_none()


async def get_orchestration_state(
    db: AsyncSession, project_id: str, user: User,
) -> dict | None:
    """Get the current deterministic SDLC state for a project.

    Returns None if project not found/not owned.
    Does not call LLM. Does not create a snapshot.
    """
    chain = await build_project_artifact_chain(project_id, user, db)
    if chain is None:
        return None

    state = evaluate_project_sdlc_state(chain)
    gate_result = evaluate_orchestration_gate(state)
    actions = build_orchestration_actions(state, project_id)

    return _build_state_response(state, gate_result, actions)


async def generate_orchestration_snapshot(
    db: AsyncSession,
    project_id: str,
    title: str,
    user: User,
    provider,
    provider_name: str,
    model_name: str,
) -> OrchestrationSnapshot | None:
    """Generate an orchestration snapshot with deterministic state + optional LLM guidance.

    Returns None if project not found/not owned.
    """
    project = await _get_project_for_user(db, project_id, user)
    if project is None:
        return None

    chain = await build_project_artifact_chain(project_id, user, db)
    if chain is None:
        return None

    state = evaluate_project_sdlc_state(chain)
    gate_result = evaluate_orchestration_gate(state)
    actions = build_orchestration_actions(state, project_id)

    state_dict = _build_state_response(state, gate_result, actions)

    # Optional LLM guidance
    guidance_dict = None
    if settings.orchestrator_use_llm_guidance and provider is not None:
        try:
            system_prompt = build_orchestrator_system_prompt()
            user_prompt = build_orchestrator_user_prompt(
                project_name=project.name,
                project_description=project.description,
                deterministic_state=state_dict,
            )
            raw_text = await provider.generate_guidance(system_prompt, user_prompt)
            guidance = parse_orchestrator_agent_output(raw_text)
            guidance_dict = guidance.model_dump()
        except (OrchestratorAgentParseError, RuntimeError):
            guidance = get_fallback_guidance()
            guidance_dict = guidance.model_dump()
    else:
        guidance = get_fallback_guidance()
        guidance_dict = guidance.model_dump()

    # Build full output combining deterministic state + guidance
    output = {
        **state_dict,
        "human_guidance": guidance_dict.get("human_guidance", {}),
        "risk_summary": guidance_dict.get("risk_summary", {}),
        "security_summary": guidance_dict.get("security_summary", {}),
        "open_questions": guidance_dict.get("open_questions", []),
    }

    snapshot = OrchestrationSnapshot(
        project_id=project_id,
        owner_id=user.id,
        title=title,
        status="generated",
        current_stage=state.current_stage,
        lifecycle_status=state.lifecycle_status,
        gate_result=gate_result,
        next_action_type=state.next_action_type,
        completion_percent=state.completion_percent,
        state_json=json.dumps(state_dict),
        output_json=json.dumps(output),
        llm_provider=provider_name,
        llm_model=model_name,
        prompt_version=ORCHESTRATOR_AGENT_PROMPT_VERSION,
    )
    db.add(snapshot)
    await db.flush()

    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=project_id,
        entity_type="orchestration_snapshot",
        entity_id=snapshot.id,
        action="created",
        metadata_json=json.dumps({
            "title": title,
            "current_stage": state.current_stage,
            "lifecycle_status": state.lifecycle_status,
            "gate_result": gate_result,
            "next_action_type": state.next_action_type,
            "completion_percent": state.completion_percent,
            "prompt_version": ORCHESTRATOR_AGENT_PROMPT_VERSION,
            "llm_provider": provider_name,
            "llm_model": model_name,
        }),
    ))

    await db.commit()
    await db.refresh(snapshot)
    return snapshot


async def list_orchestration_snapshots(
    db: AsyncSession, project_id: str, user: User,
) -> list[OrchestrationSnapshot]:
    """List orchestration snapshots for a project owned by user."""
    project = await _get_project_for_user(db, project_id, user)
    if project is None:
        return []

    result = await db.execute(
        select(OrchestrationSnapshot)
        .where(OrchestrationSnapshot.project_id == project_id)
        .order_by(OrchestrationSnapshot.created_at.desc())
    )
    return list(result.scalars().all())


async def get_snapshot_for_user(
    db: AsyncSession, snapshot_id: str, user: User,
) -> OrchestrationSnapshot | None:
    """Get a snapshot only if its project is owned by user."""
    result = await db.execute(
        select(OrchestrationSnapshot)
        .join(Project, OrchestrationSnapshot.project_id == Project.id)
        .where(OrchestrationSnapshot.id == snapshot_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


async def acknowledge_snapshot(
    db: AsyncSession, snapshot_id: str, user: User,
) -> OrchestrationSnapshot | None:
    """Acknowledge a generated snapshot. Does not approve specialist artifacts."""
    snapshot = await get_snapshot_for_user(db, snapshot_id, user)
    if snapshot is None:
        return None

    if snapshot.status != "generated":
        raise ValueError(
            f"Snapshot must be 'generated' to acknowledge, got '{snapshot.status}'"
        )

    snapshot.status = "acknowledged"
    snapshot.acknowledged_at = datetime.now(timezone.utc)

    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=snapshot.project_id,
        entity_type="orchestration_snapshot",
        entity_id=snapshot.id,
        action="acknowledged",
        metadata_json=json.dumps({
            "title": snapshot.title,
            "current_stage": snapshot.current_stage,
            "gate_result": snapshot.gate_result,
        }),
    ))

    await db.commit()
    await db.refresh(snapshot)
    return snapshot


async def archive_snapshot(
    db: AsyncSession, snapshot_id: str, user: User,
) -> OrchestrationSnapshot | None:
    """Archive a generated or acknowledged snapshot. Does not delete specialist artifacts."""
    snapshot = await get_snapshot_for_user(db, snapshot_id, user)
    if snapshot is None:
        return None

    if snapshot.status not in ("generated", "acknowledged"):
        raise ValueError(
            f"Snapshot must be 'generated' or 'acknowledged' to archive, got '{snapshot.status}'"
        )

    snapshot.status = "archived"
    snapshot.archived_at = datetime.now(timezone.utc)

    db.add(AuditLog(
        actor_user_id=user.id,
        project_id=snapshot.project_id,
        entity_type="orchestration_snapshot",
        entity_id=snapshot.id,
        action="archived",
        metadata_json=json.dumps({
            "title": snapshot.title,
            "current_stage": snapshot.current_stage,
            "gate_result": snapshot.gate_result,
        }),
    ))

    await db.commit()
    await db.refresh(snapshot)
    return snapshot


def _build_state_response(state, gate_result, actions) -> dict:
    """Build the deterministic state response dict."""
    stage_results = [
        {
            "stage": sr.stage,
            "status": sr.status,
            "artifact_id": sr.artifact_id,
            "artifact_title": sr.artifact_title,
            "gate_result": sr.gate_result,
            "readiness_result": sr.readiness_result,
            "created_at": sr.created_at,
            "updated_at": sr.updated_at,
            "notes": sr.notes,
        }
        for sr in state.stage_results
    ]
    canonical_chain = state.canonical_chain
    next_action = (
        actions.next_recommended_action.to_dict()
        if actions.next_recommended_action
        else None
    )
    available = [a.to_dict() for a in actions.available_actions]
    blocked = [a.to_dict() for a in actions.blocked_actions]

    # Build security summary from stage results
    security_gates_satisfied = []
    security_gates_pending = []
    for sr in state.stage_results:
        if sr.stage in ("security_review", "security_test_plan", "deployment_readiness"):
            if sr.status == "approved":
                security_gates_satisfied.append(sr.stage)
            elif sr.status != "missing":
                security_gates_pending.append(sr.stage)

    return {
        "current_stage": state.current_stage,
        "lifecycle_status": state.lifecycle_status,
        "gate_result": gate_result,
        "next_action_type": state.next_action_type,
        "completion_percent": state.completion_percent,
        "stage_results": stage_results,
        "canonical_chain": canonical_chain,
        "next_recommended_action": next_action,
        "available_actions": available,
        "blocked_actions": blocked,
        "security_summary": {
            "security_gates_satisfied": security_gates_satisfied,
            "security_gates_pending": security_gates_pending,
            "security_blockers": [],
            "audit_notes": [],
        },
    }
