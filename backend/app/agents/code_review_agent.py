"""Code Review Agent service — orchestrates prompt building, LLM call, and parsing."""

from typing import Protocol

from app.agents.code_review_parser import CodeReviewParseError, parse_code_review_agent_output
from app.agents.code_review_prompts import (
    CODE_REVIEW_PROMPT_VERSION,
    build_code_review_system_prompt,
    build_code_review_user_prompt,
)
from app.agents.code_review_schemas import CodeReviewAgentOutput


class CodeReviewLLMProvider(Protocol):
    """Protocol for Code Review Agent LLM providers."""

    async def generate_code_review(self, system_prompt: str, user_prompt: str) -> str:
        """Generate a code review response. Returns raw text."""
        ...


class CodeReviewAgentResult:
    """Result of a code review agent run."""

    def __init__(
        self,
        success: bool,
        output: CodeReviewAgentOutput | None = None,
        error_message: str | None = None,
        prompt_version: str = CODE_REVIEW_PROMPT_VERSION,
    ):
        self.success = success
        self.output = output
        self.error_message = error_message
        self.prompt_version = prompt_version


async def run_code_review_agent(
    provider: CodeReviewLLMProvider,
    project_name: str,
    project_description: str | None,
    planning_output: dict,
    design_output: dict,
    security_review_output: dict,
    development_plan_output: dict,
    diff_summary: dict,
    diff_text_for_review: str,
) -> CodeReviewAgentResult:
    """Run the Code Review Agent end-to-end."""
    system_prompt = build_code_review_system_prompt()
    user_prompt = build_code_review_user_prompt(
        project_name, project_description,
        planning_output, design_output,
        security_review_output, development_plan_output,
        diff_summary, diff_text_for_review,
    )

    try:
        raw_response = await provider.generate_code_review(system_prompt, user_prompt)
    except RuntimeError as e:
        return CodeReviewAgentResult(
            success=False,
            error_message=f"LLM provider error: {str(e)}",
        )

    try:
        output = parse_code_review_agent_output(raw_response)
    except CodeReviewParseError as e:
        return CodeReviewAgentResult(
            success=False,
            error_message=f"Output parsing failed: {e.message}",
        )

    return CodeReviewAgentResult(success=True, output=output)
