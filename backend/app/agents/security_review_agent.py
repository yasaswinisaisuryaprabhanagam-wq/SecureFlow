"""Security Design Review Agent service — orchestrates prompt building, LLM call, and parsing."""

from typing import Protocol

from app.agents.security_review_parser import SecurityReviewParseError, parse_security_review_agent_output
from app.agents.security_review_prompts import (
    SECURITY_REVIEW_PROMPT_VERSION,
    build_security_review_system_prompt,
    build_security_review_user_prompt,
)
from app.agents.security_review_schemas import SecurityReviewAgentOutput


class SecurityReviewLLMProvider(Protocol):
    """Protocol for Security Review Agent LLM providers."""

    async def generate_security_review(self, system_prompt: str, user_prompt: str) -> str:
        """Generate a security review response. Returns raw text."""
        ...


class SecurityReviewAgentResult:
    """Result of a security review agent run."""

    def __init__(
        self,
        success: bool,
        output: SecurityReviewAgentOutput | None = None,
        error_message: str | None = None,
        prompt_version: str = SECURITY_REVIEW_PROMPT_VERSION,
    ):
        self.success = success
        self.output = output
        self.error_message = error_message
        self.prompt_version = prompt_version


async def run_security_review_agent(
    provider: SecurityReviewLLMProvider,
    project_name: str,
    project_description: str | None,
    planning_output: dict | None,
    design_output: dict,
) -> SecurityReviewAgentResult:
    """Run the Security Design Review Agent end-to-end."""
    system_prompt = build_security_review_system_prompt()
    user_prompt = build_security_review_user_prompt(
        project_name, project_description, planning_output, design_output
    )

    try:
        raw_response = await provider.generate_security_review(system_prompt, user_prompt)
    except RuntimeError as e:
        return SecurityReviewAgentResult(
            success=False,
            error_message=f"LLM provider error: {str(e)}",
        )

    try:
        output = parse_security_review_agent_output(raw_response)
    except SecurityReviewParseError as e:
        return SecurityReviewAgentResult(
            success=False,
            error_message=f"Output parsing failed: {e.message}",
        )

    return SecurityReviewAgentResult(success=True, output=output)
