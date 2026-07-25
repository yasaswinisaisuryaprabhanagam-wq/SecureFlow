"""Execution proposal builder using deterministic Orchestrator state."""

import json
from dataclasses import dataclass, field
from typing import Optional

from app.agent_execution.input_requirements import (
    get_input_requirements,
    is_action_executable,
)
from app.orchestration.state import ProjectSDLCState


@dataclass
class AgentExecutionProposal:
    is_executable: bool
    action_type: Optional[str] = None
    specialist_agent: Optional[str] = None
    target_stage: Optional[str] = None
    label: Optional[str] = None
    description: Optional[str] = None
    required_inputs: list[dict] = field(default_factory=list)
    prerequisites: list[str] = field(default_factory=list)
    security_notes: list[str] = field(default_factory=list)
    navigation_guidance: Optional[str] = None
    current_stage: str = ""
    lifecycle_status: str = ""
    gate_result: str = ""
    completion_percent: int = 0


# Labels for non-executable actions
_NAV_LABELS = {
    "approve_or_reject_planning_draft": "Navigate to Planning to approve or reject the draft.",
    "approve_or_reject_design_artifact": "Navigate to Design to approve or reject the artifact.",
    "approve_or_reject_security_review": "Navigate to Security Reviews to approve or reject.",
    "approve_or_reject_development_plan": "Navigate to Development Plans to approve or reject.",
    "approve_or_reject_code_review": "Navigate to Code Reviews to approve or reject.",
    "approve_or_reject_test_plan": "Navigate to Test Plans to approve or reject.",
    "approve_or_reject_security_test_plan": "Navigate to Security Test Plans to approve or reject.",
    "approve_or_reject_deployment_readiness": "Navigate to Deployment Readiness to approve or reject.",
    "prepare_manual_release_or_future_deployment_execution": "All stages complete. Prepare manual release.",
    "resolve_artifact_ambiguity": "Multiple artifacts exist. Navigate to resolve ambiguity.",
    "resolve_artifact_chain": "Artifact chain has inconsistencies. Navigate to resolve.",
}


def build_execution_proposal(
    state: ProjectSDLCState, gate_result: str,
) -> AgentExecutionProposal:
    """Build an execution proposal from the deterministic Orchestrator state.

    Returns an executable proposal if the next action is a generate_* action,
    otherwise returns navigation guidance.
    """
    base = AgentExecutionProposal(
        is_executable=False,
        current_stage=state.current_stage,
        lifecycle_status=state.lifecycle_status,
        gate_result=gate_result,
        completion_percent=state.completion_percent,
    )

    next_action = state.next_action_type
    if not next_action:
        base.navigation_guidance = "No next action available. Project may be blocked or complete."
        return base

    if not is_action_executable(next_action):
        base.navigation_guidance = _NAV_LABELS.get(
            next_action, f"Action '{next_action}' requires manual navigation."
        )
        return base

    reqs = get_input_requirements(next_action)
    if reqs is None:
        base.navigation_guidance = f"No input requirements defined for '{next_action}'."
        return base

    all_inputs = [
        {"name": f.name, "label": f.label, "field_type": f.field_type,
         "required": f.required, "max_length": f.max_length,
         "options": f.options, "description": f.description}
        for f in reqs.stored_inputs + reqs.runtime_inputs
    ]

    return AgentExecutionProposal(
        is_executable=True,
        action_type=reqs.action_type,
        specialist_agent=reqs.specialist_agent,
        target_stage=reqs.target_stage,
        label=f"Execute: {reqs.action_type.replace('_', ' ').title()}",
        description=f"Generate a {reqs.target_stage.replace('_', ' ')} artifact.",
        required_inputs=all_inputs,
        prerequisites=list(reqs.prerequisites),
        security_notes=list(reqs.security_notes),
        current_stage=state.current_stage,
        lifecycle_status=state.lifecycle_status,
        gate_result=gate_result,
        completion_percent=state.completion_percent,
    )
