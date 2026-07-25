"""Agent execution request service layer.

Coordinates proposal, validation, stale checks, execution, and audit logging.
Does not duplicate specialist logic. Reuses Orchestrator state.
"""

import json
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent_execution.executor import execute_agent_request
from app.agent_execution.input_requirements import get_input_requirements, is_action_executable
from app.agent_execution.proposal import build_execution_proposal
from app.observability.service import record_execution_event
from app.observability.categories import classify_failure as _classify_failure
from app.agent_execution.stale_check import check_execution_request_staleness
from app.agent_execution.validation import (
    validate_for_approval,
    validate_for_cancellation,
    validate_for_execution,
    validate_for_rejection,
    validate_stored_inputs,
)
from app.config import settings
from app.models import AgentExecutionRequest, AuditLog, Project, User
from app.orchestration.chain import build_project_artifact_chain
from app.orchestration.gate import evaluate_orchestration_gate
from app.orchestration.state import evaluate_project_sdlc_state


async def _get_project_for_user(db: AsyncSession, project_id: str, user: User):
    result = await db.execute(
        select(Project).where(Project.id == project_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


async def _get_current_state(db, project_id, user):
    """Get fresh deterministic state."""
    chain = await build_project_artifact_chain(project_id, user, db)
    if chain is None:
        return None, None, None
    state = evaluate_project_sdlc_state(chain)
    gate = evaluate_orchestration_gate(state)
    return state, gate, state.canonical_chain


async def _get_request_for_user(db: AsyncSession, request_id: str, user: User):
    """Get execution request only if user owns the project."""
    result = await db.execute(
        select(AgentExecutionRequest)
        .join(Project, AgentExecutionRequest.project_id == Project.id)
        .where(AgentExecutionRequest.id == request_id, Project.owner_id == user.id)
    )
    return result.scalar_one_or_none()


def _audit(db, user_id, project_id, entity_id, action, metadata):
    """Helper to add an audit log."""
    # Remove sensitive fields from metadata
    safe = {k: v for k, v in metadata.items()
            if k not in ("diff_text", "api_key", "secret", "password", "token")}
    db.add(AuditLog(
        actor_user_id=user_id,
        project_id=project_id,
        entity_type="agent_execution_request",
        entity_id=entity_id,
        action=action,
        metadata_json=json.dumps(safe, default=str),
    ))


# Map audit actions to event types/categories
_EVENT_MAP = {
    "created": ("proposed", "lifecycle"),
    "updated": ("inputs_updated", "lifecycle"),
    "approved": ("approved", "approval"),
    "rejected": ("rejected", "approval"),
    "executing": ("executing", "execution"),
    "executed": ("executed", "execution"),
    "failed": ("failed", "failure"),
    "cancelled": ("cancelled", "cancellation"),
    "stale": ("stale", "staleness"),
}


def _record(db, user_id, req, action, message, safe_details=None, duration_ms=None):
    """Record an observability event alongside audit."""
    event_type, event_category = _EVENT_MAP.get(action, (action, "lifecycle"))
    record_execution_event(
        db, req.project_id, req.owner_id, req.id,
        event_type=event_type, event_category=event_category,
        event_status=req.status, action_type=req.action_type,
        specialist_agent=req.specialist_agent, target_stage=req.target_stage,
        message=message, user_id=user_id,
        safe_details=safe_details, duration_ms=duration_ms,
    )


async def get_next_executable_action(db: AsyncSession, project_id: str, user: User):
    """Get the next executable action proposal for a project."""
    project = await _get_project_for_user(db, project_id, user)
    if project is None:
        return None

    state, gate, _ = await _get_current_state(db, project_id, user)
    if state is None:
        return None

    return build_execution_proposal(state, gate)


async def propose_execution_request(
    db: AsyncSession, project_id: str, title: str, action_type: str,
    source_snapshot_id: str | None, user: User,
) -> AgentExecutionRequest | None:
    """Create a new execution request."""
    project = await _get_project_for_user(db, project_id, user)
    if project is None:
        return None

    if not is_action_executable(action_type):
        raise ValueError(f"Action '{action_type}' is not executable in this MVP.")

    state, gate, canonical = await _get_current_state(db, project_id, user)
    if state is None:
        return None

    # Action must match current next action
    if state.next_action_type != action_type:
        raise ValueError(
            f"Action '{action_type}' does not match current next action '{state.next_action_type}'."
        )

    reqs = get_input_requirements(action_type)
    if reqs is None:
        raise ValueError(f"No input requirements for '{action_type}'.")

    # Determine initial status
    has_required_stored = len(reqs.stored_inputs) == 0
    status = "ready_for_approval" if has_required_stored else "inputs_required"

    sensitive_policy = {}
    for inp in reqs.runtime_inputs:
        sensitive_policy[inp.name] = "Must be supplied at execution time, not stored."

    state_dict = {
        "current_stage": state.current_stage,
        "lifecycle_status": state.lifecycle_status,
        "gate_result": gate,
        "next_action_type": state.next_action_type,
        "completion_percent": state.completion_percent,
        "canonical_chain": canonical,
    }

    req = AgentExecutionRequest(
        project_id=project_id,
        owner_id=user.id,
        source_snapshot_id=source_snapshot_id,
        action_type=action_type,
        specialist_agent=reqs.specialist_agent,
        target_stage=reqs.target_stage,
        title=title,
        status=status,
        required_inputs_json=json.dumps(reqs.to_dict()),
        sensitive_input_policy_json=json.dumps(sensitive_policy) if sensitive_policy else None,
        prerequisite_summary_json=json.dumps(reqs.prerequisites),
        deterministic_state_json=json.dumps(state_dict),
    )
    db.add(req)
    await db.flush()

    _audit(db, user.id, project_id, req.id, "created", {
        "title": title, "action_type": action_type,
        "specialist_agent": reqs.specialist_agent,
        "target_stage": reqs.target_stage, "status": status,
    })
    _record(db, user.id, req, "created", f"Execution request proposed: {title}")

    await db.commit()
    await db.refresh(req)
    return req


async def update_request_inputs(
    db: AsyncSession, request_id: str, inputs: dict,
    runtime_input_summary: dict | None, user: User,
) -> AgentExecutionRequest | None:
    """Update stored inputs on a request."""
    req = await _get_request_for_user(db, request_id, user)
    if req is None:
        return None

    if req.status not in ("proposed", "inputs_required"):
        raise ValueError(f"Cannot update inputs for request with status '{req.status}'.")

    # Validate inputs
    max_chars = getattr(settings, "agent_execution_max_input_chars", 60000)
    v = validate_stored_inputs(req.action_type, inputs, max_chars)
    if not v.valid:
        raise ValueError(v.error)

    # Build provided inputs (never store raw diff)
    provided = dict(inputs)
    if "diff_text" in provided:
        del provided["diff_text"]

    # Add runtime summary if provided
    if runtime_input_summary:
        provided["_runtime_input_summary"] = runtime_input_summary

    req.provided_inputs_json = json.dumps(provided)
    req.inputs_updated_at = datetime.now(timezone.utc)

    # Check if all required stored inputs are present
    reqs = get_input_requirements(req.action_type)
    all_present = True
    if reqs:
        for inp in reqs.stored_inputs:
            if inp.required and not provided.get(inp.name):
                all_present = False
                break

    if all_present:
        req.status = "ready_for_approval"
    else:
        req.status = "inputs_required"

    _audit(db, user.id, req.project_id, req.id, "updated", {
        "title": req.title, "action_type": req.action_type, "status": req.status,
    })
    _record(db, user.id, req, "updated", f"Inputs updated, status: {req.status}")

    await db.commit()
    await db.refresh(req)
    return req


async def approve_request(
    db: AsyncSession, request_id: str, user: User,
) -> AgentExecutionRequest | None:
    """Approve an execution request after re-checking state."""
    req = await _get_request_for_user(db, request_id, user)
    if req is None:
        return None

    state, gate, _ = await _get_current_state(db, req.project_id, user)
    if state is None:
        raise ValueError("Cannot load project state.")

    v = validate_for_approval(
        req.status, req.action_type, req.deterministic_state_json, state, gate,
    )
    if not v.valid:
        # Mark stale if staleness caused the failure
        stale = check_execution_request_staleness(
            req.action_type, req.deterministic_state_json, state, gate,
        )
        if stale.is_stale:
            req.status = "stale"
            req.stale_reason = stale.reason
            req.stale_at = datetime.now(timezone.utc)
            _audit(db, user.id, req.project_id, req.id, "stale", {
                "title": req.title, "reason": stale.reason,
            })
            _record(db, user.id, req, "stale", f"Request became stale: {stale.reason[:200]}")
            await db.commit()
            await db.refresh(req)
        raise ValueError(v.error)

    req.status = "approved"
    req.approved_at = datetime.now(timezone.utc)
    req.approved_by_user_id = user.id

    _audit(db, user.id, req.project_id, req.id, "approved", {
        "title": req.title, "action_type": req.action_type,
        "specialist_agent": req.specialist_agent,
    })
    _record(db, user.id, req, "approved", f"Request approved for {req.action_type}")

    await db.commit()
    await db.refresh(req)
    return req


async def reject_request(
    db: AsyncSession, request_id: str, reason: str | None, user: User,
) -> AgentExecutionRequest | None:
    """Reject an execution request."""
    req = await _get_request_for_user(db, request_id, user)
    if req is None:
        return None

    v = validate_for_rejection(req.status)
    if not v.valid:
        raise ValueError(v.error)

    req.status = "rejected"
    req.rejected_at = datetime.now(timezone.utc)
    req.rejected_by_user_id = user.id

    _audit(db, user.id, req.project_id, req.id, "rejected", {
        "title": req.title, "action_type": req.action_type,
        "reason": (reason or "")[:500],
    })
    _record(db, user.id, req, "rejected", f"Request rejected: {(reason or 'no reason')[:200]}")

    await db.commit()
    await db.refresh(req)
    return req


async def cancel_request(
    db: AsyncSession, request_id: str, user: User,
) -> AgentExecutionRequest | None:
    """Cancel an execution request."""
    req = await _get_request_for_user(db, request_id, user)
    if req is None:
        return None

    v = validate_for_cancellation(req.status)
    if not v.valid:
        raise ValueError(v.error)

    req.status = "cancelled"
    req.cancelled_at = datetime.now(timezone.utc)
    req.cancelled_by_user_id = user.id

    _audit(db, user.id, req.project_id, req.id, "cancelled", {
        "title": req.title, "action_type": req.action_type,
    })
    _record(db, user.id, req, "cancelled", f"Request cancelled: {req.title}")

    await db.commit()
    await db.refresh(req)
    return req


async def execute_request(
    db: AsyncSession, request_id: str, runtime_inputs: dict | None, user: User,
) -> AgentExecutionRequest | None:
    """Execute an approved request after re-validating state."""
    req = await _get_request_for_user(db, request_id, user)
    if req is None:
        return None

    state, gate, canonical = await _get_current_state(db, req.project_id, user)
    if state is None:
        raise ValueError("Cannot load project state.")

    provided = json.loads(req.provided_inputs_json) if req.provided_inputs_json else {}

    v = validate_for_execution(
        req.status, req.action_type, req.deterministic_state_json,
        provided, runtime_inputs, state, gate,
    )
    if not v.valid:
        stale = check_execution_request_staleness(
            req.action_type, req.deterministic_state_json, state, gate,
        )
        if stale.is_stale:
            req.status = "stale"
            req.stale_reason = stale.reason
            req.stale_at = datetime.now(timezone.utc)
            _audit(db, user.id, req.project_id, req.id, "stale", {
                "title": req.title, "reason": stale.reason,
            })
            _record(db, user.id, req, "stale", f"Request stale at execution: {stale.reason[:200]}")
            await db.commit()
            await db.refresh(req)
        raise ValueError(v.error)

    # Mark executing
    req.status = "executing"
    req.executing_at = datetime.now(timezone.utc)
    req.executed_by_user_id = user.id
    await db.flush()

    _audit(db, user.id, req.project_id, req.id, "executing", {
        "title": req.title, "action_type": req.action_type,
        "specialist_agent": req.specialist_agent,
    })
    _record(db, user.id, req, "executing", f"Execution started: {req.specialist_agent}")

    # Execute
    result = await execute_agent_request(
        action_type=req.action_type,
        specialist_agent=req.specialist_agent,
        provided_inputs=provided,
        runtime_inputs=runtime_inputs,
        canonical_chain=canonical or {},
        user=user,
        db=db,
        project_id=req.project_id,
    )

    if result.success:
        req.status = "executed"
        req.executed_at = datetime.now(timezone.utc)
        req.result_artifact_type = result.artifact_type
        req.result_artifact_id = result.artifact_id
        req.result_summary_json = json.dumps({
            "artifact_type": result.artifact_type,
            "artifact_id": result.artifact_id,
            "artifact_title": result.artifact_title,
            "artifact_status": result.artifact_status,
        })
        _audit(db, user.id, req.project_id, req.id, "executed", {
            "title": req.title, "action_type": req.action_type,
            "specialist_agent": req.specialist_agent,
            "result_artifact_type": result.artifact_type,
            "result_artifact_id": result.artifact_id,
        })
        duration = None
        if req.executing_at and req.executed_at:
            duration = int((req.executed_at - req.executing_at).total_seconds() * 1000)
        _record(db, user.id, req, "executed",
                f"Execution succeeded: {result.artifact_type}",
                safe_details={"result_artifact_type": result.artifact_type, "result_artifact_id": result.artifact_id},
                duration_ms=duration)
    else:
        req.status = "failed"
        req.failed_at = datetime.now(timezone.utc)
        req.failure_reason = (result.error or "Unknown error")[:2000]
        _audit(db, user.id, req.project_id, req.id, "failed", {
            "title": req.title, "action_type": req.action_type,
            "failure_reason": req.failure_reason,
        })
        _record(db, user.id, req, "failed",
                f"Execution failed: {req.failure_reason[:200]}",
                safe_details={"failure_category": _classify_failure(req.failure_reason)})

    await db.commit()
    await db.refresh(req)
    return req


async def list_requests(
    db: AsyncSession, project_id: str, user: User,
) -> list[AgentExecutionRequest]:
    """List execution requests for a project owned by user."""
    project = await _get_project_for_user(db, project_id, user)
    if project is None:
        return []
    result = await db.execute(
        select(AgentExecutionRequest)
        .where(AgentExecutionRequest.project_id == project_id)
        .order_by(AgentExecutionRequest.created_at.desc())
    )
    return list(result.scalars().all())


async def get_request_detail(
    db: AsyncSession, request_id: str, user: User,
) -> AgentExecutionRequest | None:
    return await _get_request_for_user(db, request_id, user)
