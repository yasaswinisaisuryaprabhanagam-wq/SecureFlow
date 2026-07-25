"""Development Agent service — orchestrates prompt building, LLM call, and parsing."""

from typing import Protocol

from app.agents.development_parser import DevelopmentParseError, parse_development_agent_output
from app.agents.development_prompts import (
    DEVELOPMENT_PROMPT_VERSION,
    build_development_system_prompt,
    build_development_user_prompt,
)
from app.agents.development_schemas import DevelopmentAgentOutput


class DevelopmentLLMProvider(Protocol):
    """Protocol for Development Agent LLM providers."""

    async def generate_development_plan(self, system_prompt: str, user_prompt: str) -> str:
        """Generate a development plan response. Returns raw text."""
        ...


class DevelopmentAgentResult:
    """Result of a development agent run."""

    def __init__(
        self,
        success: bool,
        output: DevelopmentAgentOutput | None = None,
        error_message: str | None = None,
        prompt_version: str = DEVELOPMENT_PROMPT_VERSION,
    ):
        self.success = success
        self.output = output
        self.error_message = error_message
        self.prompt_version = prompt_version


async def run_development_agent(
    provider: DevelopmentLLMProvider,
    project_name: str,
    project_description: str | None,
    planning_output: dict,
    design_output: dict,
    security_review_output: dict,
    security_gate_result: str,
) -> DevelopmentAgentResult:
    """Run the Development Agent end-to-end."""
    system_prompt = build_development_system_prompt()
    user_prompt = build_development_user_prompt(
        project_name, project_description,
        planning_output, design_output,
        security_review_output, security_gate_result,
    )

    try:
        raw_response = await provider.generate_development_plan(system_prompt, user_prompt)
    except RuntimeError as e:
        return DevelopmentAgentResult(
            success=False,
            error_message=f"LLM provider error: {str(e)}",
        )

    try:
        output = parse_development_agent_output(raw_response)
    except DevelopmentParseError as e:
        return DevelopmentAgentResult(
            success=False,
            error_message=f"Output parsing failed: {e.message}",
        )

    return DevelopmentAgentResult(success=True, output=output)
