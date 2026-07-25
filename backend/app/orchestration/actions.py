"""Deterministic action recommendation logic for orchestration.

Builds the next recommended action, available actions, and blocked actions
based on the deterministic SDLC state. Does not execute anything.
"""

from dataclasses import dataclass, field
from typing import Optional

from app.orchestration.state import ProjectSDLCState


@dataclass
class ActionRecommendation:
    action_type: str
    label: str
    description: str
    target_route: str
    allowed: bool
    blocked_reason: Optional[str] = None
    required_artifacts: list[str] = field(default_factory=list)
    security_notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "action_type": self.action_type,
            "label": self.label,
            "description": self.description,
            "target_route": self.target_route,
            "allowed": self.allowed,
            "blocked_reason": self.blocked_reason,
            "required_artifacts": self.required_artifacts,
            "security_notes": self.security_notes,
        }


@dataclass
class OrchestrationActions:
    next_recommended_action: Optional[ActionRecommendation]
    available_actions: list[ActionRecommendation]
    blocked_actions: list[ActionRecommendation]


# --- Action definitions ---

_ACTION_DEFS = {
    "generate_planning_draft": ActionRecommendation(
        action_type="generate_planning_draft",
        label="Generate Planning Draft",
        description="Create a planning draft for this project.",
        target_route="/projects/{project_id}/planning",
        allowed=True,
        required_artifacts=[],
        security_notes=["Planning should include security requirements."],
    ),
    "approve_or_reject_planning_draft": ActionRecommendation(
        action_type="approve_or_reject_planning_draft",
        label="Approve or Reject Planning Draft",
        description="Review and approve or reject the generated planning draft.",
        target_route="/projects/{project_id}/planning",
        allowed=True,
        required_artifacts=["generated_planning_draft"],
        security_notes=[],
    ),
    "generate_design_artifact": ActionRecommendation(
        action_type="generate_design_artifact",
        label="Generate Design Artifact",
        description="Create a technical design from the approved planning draft.",
        target_route="/projects/{project_id}/design",
        allowed=True,
        required_artifacts=["approved_planning_draft"],
        security_notes=["Design must include authorization and audit requirements."],
    ),
    "approve_or_reject_design_artifact": ActionRecommendation(
        action_type="approve_or_reject_design_artifact",
        label="Approve or Reject Design Artifact",
        description="Review and approve or reject the generated design artifact.",
        target_route="/projects/{project_id}/design",
        allowed=True,
        required_artifacts=["generated_design_artifact"],
        security_notes=[],
    ),
    "generate_security_review": ActionRecommendation(
        action_type="generate_security_review",
        label="Generate Security Design Review",
        description="Generate a security design review from the approved design.",
        target_route="/projects/{project_id}/security-reviews",
        allowed=True,
        required_artifacts=["approved_design_artifact"],
        security_notes=["Security review is mandatory before development."],
    ),
    "approve_or_reject_security_review": ActionRecommendation(
        action_type="approve_or_reject_security_review",
        label="Approve or Reject Security Review",
        description="Review and approve or reject the security design review.",
        target_route="/projects/{project_id}/security-reviews",
        allowed=True,
        required_artifacts=["generated_security_review"],
        security_notes=["Check gate result before approving."],
    ),
    "generate_development_plan": ActionRecommendation(
        action_type="generate_development_plan",
        label="Generate Development Plan",
        description="Generate a development plan from the approved security review.",
        target_route="/projects/{project_id}/development-plans",
        allowed=True,
        required_artifacts=["approved_security_review"],
        security_notes=[],
    ),
    "approve_or_reject_development_plan": ActionRecommendation(
        action_type="approve_or_reject_development_plan",
        label="Approve or Reject Development Plan",
        description="Review and approve or reject the development plan.",
        target_route="/projects/{project_id}/development-plans",
        allowed=True,
        required_artifacts=["generated_development_plan"],
        security_notes=[],
    ),
    "generate_code_review": ActionRecommendation(
        action_type="generate_code_review",
        label="Generate Code Review",
        description="Generate a code review from the approved development plan.",
        target_route="/projects/{project_id}/code-reviews",
        allowed=True,
        required_artifacts=["approved_development_plan"],
        security_notes=["Code review checks security vulnerabilities."],
    ),
    "approve_or_reject_code_review": ActionRecommendation(
        action_type="approve_or_reject_code_review",
        label="Approve or Reject Code Review",
        description="Review and approve or reject the code review.",
        target_route="/projects/{project_id}/code-reviews",
        allowed=True,
        required_artifacts=["generated_code_review"],
        security_notes=["Only approve if gate result is 'pass'."],
    ),
    "generate_test_plan": ActionRecommendation(
        action_type="generate_test_plan",
        label="Generate Test Plan",
        description="Generate a test plan from the approved code review.",
        target_route="/projects/{project_id}/test-plans",
        allowed=True,
        required_artifacts=["approved_code_review"],
        security_notes=[],
    ),
    "approve_or_reject_test_plan": ActionRecommendation(
        action_type="approve_or_reject_test_plan",
        label="Approve or Reject Test Plan",
        description="Review and approve or reject the test plan.",
        target_route="/projects/{project_id}/test-plans",
        allowed=True,
        required_artifacts=["generated_test_plan"],
        security_notes=[],
    ),
    "generate_security_test_plan": ActionRecommendation(
        action_type="generate_security_test_plan",
        label="Generate Security Test Plan",
        description="Generate a security test plan from the approved test plan.",
        target_route="/projects/{project_id}/security-test-plans",
        allowed=True,
        required_artifacts=["approved_test_plan"],
        security_notes=["Security testing is mandatory before deployment."],
    ),
    "approve_or_reject_security_test_plan": ActionRecommendation(
        action_type="approve_or_reject_security_test_plan",
        label="Approve or Reject Security Test Plan",
        description="Review and approve or reject the security test plan.",
        target_route="/projects/{project_id}/security-test-plans",
        allowed=True,
        required_artifacts=["generated_security_test_plan"],
        security_notes=["Only approve if plan gate result is 'ready'."],
    ),
    "generate_deployment_readiness": ActionRecommendation(
        action_type="generate_deployment_readiness",
        label="Generate Deployment Readiness",
        description="Generate deployment readiness from the approved security test plan.",
        target_route="/projects/{project_id}/deployment-readiness",
        allowed=True,
        required_artifacts=["approved_security_test_plan"],
        security_notes=["Deployment readiness verifies all security gates."],
    ),
    "approve_or_reject_deployment_readiness": ActionRecommendation(
        action_type="approve_or_reject_deployment_readiness",
        label="Approve or Reject Deployment Readiness",
        description="Review and approve or reject the deployment readiness artifact.",
        target_route="/projects/{project_id}/deployment-readiness",
        allowed=True,
        required_artifacts=["generated_deployment_readiness"],
        security_notes=["Only approve if deployment gate is 'ready'."],
    ),
    "prepare_manual_release_or_future_deployment_execution": ActionRecommendation(
        action_type="prepare_manual_release_or_future_deployment_execution",
        label="Prepare Manual Release",
        description="All SDLC stages complete. Prepare for manual release.",
        target_route="/projects/{project_id}/deployment-readiness",
        allowed=True,
        required_artifacts=["approved_deployment_readiness"],
        security_notes=["Verify all security gates before releasing."],
    ),
    "resolve_artifact_ambiguity": ActionRecommendation(
        action_type="resolve_artifact_ambiguity",
        label="Resolve Artifact Ambiguity",
        description="Multiple generated artifacts exist for the same stage. Approve or reject to resolve.",
        target_route="/projects/{project_id}/orchestration",
        allowed=True,
        required_artifacts=[],
        security_notes=["Ambiguous artifacts may indicate conflicting work."],
    ),
    "resolve_artifact_chain": ActionRecommendation(
        action_type="resolve_artifact_chain",
        label="Resolve Artifact Chain",
        description="The artifact chain has inconsistencies that need human review.",
        target_route="/projects/{project_id}/orchestration",
        allowed=True,
        required_artifacts=[],
        security_notes=[],
    ),
}

# Ordered stages for determining blocked downstream actions
_STAGE_ORDER = [
    "generate_planning_draft",
    "approve_or_reject_planning_draft",
    "generate_design_artifact",
    "approve_or_reject_design_artifact",
    "generate_security_review",
    "approve_or_reject_security_review",
    "generate_development_plan",
    "approve_or_reject_development_plan",
    "generate_code_review",
    "approve_or_reject_code_review",
    "generate_test_plan",
    "approve_or_reject_test_plan",
    "generate_security_test_plan",
    "approve_or_reject_security_test_plan",
    "generate_deployment_readiness",
    "approve_or_reject_deployment_readiness",
    "prepare_manual_release_or_future_deployment_execution",
]


def build_orchestration_actions(
    state: ProjectSDLCState, project_id: str
) -> OrchestrationActions:
    """Build the next recommended action, available actions, and blocked actions."""
    next_action = None
    available = []
    blocked = []

    if state.next_action_type and state.next_action_type in _ACTION_DEFS:
        template = _ACTION_DEFS[state.next_action_type]
        next_action = _instantiate(template, project_id, allowed=True)
        available.append(next_action)

    # Determine blocked downstream actions
    if state.next_action_type in _STAGE_ORDER:
        current_idx = _STAGE_ORDER.index(state.next_action_type)
        for action_type in _STAGE_ORDER[current_idx + 1:]:
            if action_type in _ACTION_DEFS:
                template = _ACTION_DEFS[action_type]
                reason = f"Blocked: upstream action '{state.next_action_type}' must complete first."
                action = _instantiate(
                    template, project_id, allowed=False, blocked_reason=reason
                )
                blocked.append(action)

    return OrchestrationActions(
        next_recommended_action=next_action,
        available_actions=available,
        blocked_actions=blocked,
    )


def _instantiate(
    template: ActionRecommendation,
    project_id: str,
    allowed: bool = True,
    blocked_reason: Optional[str] = None,
) -> ActionRecommendation:
    """Create a concrete action from a template, substituting project_id."""
    return ActionRecommendation(
        action_type=template.action_type,
        label=template.label,
        description=template.description,
        target_route=template.target_route.replace("{project_id}", project_id),
        allowed=allowed,
        blocked_reason=blocked_reason,
        required_artifacts=list(template.required_artifacts),
        security_notes=list(template.security_notes),
    )
