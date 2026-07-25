"""Deployment Readiness Agent service — orchestrates prompt building, LLM call, and parsing."""

from typing import Protocol

from app.agents.deployment_readiness_parser import (
    DeploymentReadinessAgentParseError,
    parse_deployment_readiness_agent_output,
)
from app.agents.deployment_readiness_prompts import (
    DEPLOYMENT_READINESS_AGENT_PROMPT_VERSION,
    build_deployment_readiness_system_prompt,
    build_deployment_readiness_user_prompt,
)
from app.agents.deployment_readiness_schemas import DeploymentReadinessAgentOutput


class DeploymentReadinessLLMProvider(Protocol):
    """Protocol for Deployment Readiness Agent LLM providers."""

    async def generate_deployment_readiness(
        self, system_prompt: str, user_prompt: str
    ) -> str:
        """Generate a deployment readiness response. Returns raw text."""
        ...


class DeploymentReadinessAgentResult:
    """Result container for Deployment Readiness Agent execution."""

    def __init__(
        self,
        success: bool,
        output: DeploymentReadinessAgentOutput | None = None,
        error_message: str | None = None,
        prompt_version: str = DEPLOYMENT_READINESS_AGENT_PROMPT_VERSION,
    ):
        self.success = success
        self.output = output
        self.error_message = error_message
        self.prompt_version = prompt_version


async def run_deployment_readiness_agent(
    provider: DeploymentReadinessLLMProvider,
    project_name: str,
    project_description: str | None,
    target_environment: str | None,
    release_notes: str | None,
    planning_output: dict,
    design_output: dict,
    security_review_output: dict,
    development_plan_output: dict,
    code_review_output: dict,
    test_plan_output: dict,
    security_test_plan_output: dict,
    diff_summary: dict,
    deployment_focus: dict,
) -> DeploymentReadinessAgentResult:
    """Run the Deployment Readiness Agent to produce a deployment readiness plan."""
    system_prompt = build_deployment_readiness_system_prompt()
    user_prompt = build_deployment_readiness_user_prompt(
        project_name=project_name,
        project_description=project_description,
        target_environment=target_environment,
        release_notes=release_notes,
        planning_output=planning_output,
        design_output=design_output,
        security_review_output=security_review_output,
        development_plan_output=development_plan_output,
        code_review_output=code_review_output,
        test_plan_output=test_plan_output,
        security_test_plan_output=security_test_plan_output,
        diff_summary=diff_summary,
        deployment_focus=deployment_focus,
    )

    try:
        raw_response = await provider.generate_deployment_readiness(
            system_prompt, user_prompt
        )
    except RuntimeError as e:
        return DeploymentReadinessAgentResult(
            success=False, error_message=f"LLM provider error: {str(e)}"
        )

    try:
        output = parse_deployment_readiness_agent_output(raw_response)
    except DeploymentReadinessAgentParseError as e:
        return DeploymentReadinessAgentResult(
            success=False, error_message=f"Output parsing failed: {e.message}"
        )

    return DeploymentReadinessAgentResult(success=True, output=output)
