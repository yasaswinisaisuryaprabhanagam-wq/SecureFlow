"""Input requirements for each executable action type."""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class InputField:
    name: str
    label: str
    field_type: str  # string, text, select, sensitive_runtime_input
    required: bool = True
    max_length: int = 60000
    options: list[str] = field(default_factory=list)
    description: str = ""


@dataclass
class AgentExecutionInputRequirements:
    action_type: str
    specialist_agent: str
    target_stage: str
    result_artifact_type: str
    stored_inputs: list[InputField]
    runtime_inputs: list[InputField]
    inferred_artifacts: list[str]
    prerequisites: list[str]
    security_notes: list[str]

    def to_dict(self) -> dict:
        return {
            "action_type": self.action_type,
            "specialist_agent": self.specialist_agent,
            "target_stage": self.target_stage,
            "result_artifact_type": self.result_artifact_type,
            "stored_inputs": [
                {"name": f.name, "label": f.label, "field_type": f.field_type,
                 "required": f.required, "max_length": f.max_length,
                 "options": f.options, "description": f.description}
                for f in self.stored_inputs
            ],
            "runtime_inputs": [
                {"name": f.name, "label": f.label, "field_type": f.field_type,
                 "required": f.required, "max_length": f.max_length,
                 "options": f.options, "description": f.description}
                for f in self.runtime_inputs
            ],
            "inferred_artifacts": self.inferred_artifacts,
            "prerequisites": self.prerequisites,
            "security_notes": self.security_notes,
        }


_REQUIREMENTS: dict[str, AgentExecutionInputRequirements] = {
    "generate_planning_draft": AgentExecutionInputRequirements(
        action_type="generate_planning_draft",
        specialist_agent="planning_agent",
        target_stage="planning",
        result_artifact_type="planning_draft",
        stored_inputs=[
            InputField("title", "Planning Draft Title", "string", max_length=300),
            InputField("idea", "Project Idea", "text", max_length=60000,
                        description="Describe the project idea for planning."),
        ],
        runtime_inputs=[],
        inferred_artifacts=[],
        prerequisites=[],
        security_notes=["Planning should include security requirements."],
    ),
    "generate_design_artifact": AgentExecutionInputRequirements(
        action_type="generate_design_artifact",
        specialist_agent="design_handoff_agent",
        target_stage="design",
        result_artifact_type="design_artifact",
        stored_inputs=[
            InputField("title", "Design Artifact Title", "string", max_length=300),
        ],
        runtime_inputs=[],
        inferred_artifacts=["approved_planning_draft"],
        prerequisites=["Approved Planning Draft"],
        security_notes=["Design must include authorization and audit requirements."],
    ),
    "generate_security_review": AgentExecutionInputRequirements(
        action_type="generate_security_review",
        specialist_agent="security_design_review_agent",
        target_stage="security_review",
        result_artifact_type="security_review_artifact",
        stored_inputs=[
            InputField("title", "Security Review Title", "string", max_length=300),
        ],
        runtime_inputs=[],
        inferred_artifacts=["approved_design_artifact"],
        prerequisites=["Approved Design Artifact"],
        security_notes=["Security review is mandatory before development."],
    ),
    "generate_development_plan": AgentExecutionInputRequirements(
        action_type="generate_development_plan",
        specialist_agent="development_agent",
        target_stage="development_plan",
        result_artifact_type="development_plan_artifact",
        stored_inputs=[
            InputField("title", "Development Plan Title", "string", max_length=300),
        ],
        runtime_inputs=[],
        inferred_artifacts=["approved_security_review"],
        prerequisites=["Approved Security Review (pass gate)"],
        security_notes=[],
    ),
    "generate_code_review": AgentExecutionInputRequirements(
        action_type="generate_code_review",
        specialist_agent="code_review_agent",
        target_stage="code_review",
        result_artifact_type="code_review_artifact",
        stored_inputs=[
            InputField("title", "Code Review Title", "string", max_length=300),
        ],
        runtime_inputs=[
            InputField("diff_text", "Unified Diff", "sensitive_runtime_input",
                        max_length=60000,
                        description="Unified diff text to review."),
        ],
        inferred_artifacts=["approved_development_plan"],
        prerequisites=["Approved Development Plan"],
        security_notes=["Code review checks security vulnerabilities.",
                         "Raw diff is not stored by default."],
    ),
    "generate_test_plan": AgentExecutionInputRequirements(
        action_type="generate_test_plan",
        specialist_agent="test_agent",
        target_stage="test_plan",
        result_artifact_type="test_plan_artifact",
        stored_inputs=[
            InputField("title", "Test Plan Title", "string", max_length=300),
        ],
        runtime_inputs=[
            InputField("diff_text", "Unified Diff", "sensitive_runtime_input",
                        max_length=60000,
                        description="Same diff used for code review."),
        ],
        inferred_artifacts=["approved_code_review (pass gate)"],
        prerequisites=["Approved Code Review (pass gate)"],
        security_notes=["Diff hash must match code review diff hash."],
    ),
    "generate_security_test_plan": AgentExecutionInputRequirements(
        action_type="generate_security_test_plan",
        specialist_agent="security_test_agent",
        target_stage="security_test_plan",
        result_artifact_type="security_test_plan_artifact",
        stored_inputs=[
            InputField("title", "Security Test Plan Title", "string", max_length=300),
        ],
        runtime_inputs=[
            InputField("diff_text", "Unified Diff", "sensitive_runtime_input",
                        max_length=60000,
                        description="Same diff used for code review and test plan."),
        ],
        inferred_artifacts=["approved_test_plan"],
        prerequisites=["Approved Test Plan"],
        security_notes=["Security testing is mandatory before deployment.",
                         "Diff hash must match upstream artifacts."],
    ),
    "generate_deployment_readiness": AgentExecutionInputRequirements(
        action_type="generate_deployment_readiness",
        specialist_agent="deployment_readiness_agent",
        target_stage="deployment_readiness",
        result_artifact_type="deployment_readiness_artifact",
        stored_inputs=[
            InputField("title", "Deployment Readiness Title", "string", max_length=300),
            InputField("target_environment", "Target Environment", "select",
                        options=["local", "development", "staging", "production", "unknown"]),
            InputField("release_notes", "Release Notes", "text", required=False,
                        max_length=10000, description="Optional release notes."),
        ],
        runtime_inputs=[
            InputField("diff_text", "Unified Diff", "sensitive_runtime_input",
                        max_length=60000,
                        description="Same diff used for previous stages."),
        ],
        inferred_artifacts=["approved_security_test_plan (ready gate)"],
        prerequisites=["Approved Security Test Plan (ready gate)"],
        security_notes=["Deployment readiness verifies all security gates.",
                         "Diff hash must match upstream artifacts."],
    ),
}


EXECUTABLE_ACTIONS = set(_REQUIREMENTS.keys())


def get_input_requirements(action_type: str) -> AgentExecutionInputRequirements | None:
    """Get input requirements for an executable action type."""
    return _REQUIREMENTS.get(action_type)


def is_action_executable(action_type: str) -> bool:
    """Check if an action type supports controlled execution."""
    return action_type in EXECUTABLE_ACTIONS
