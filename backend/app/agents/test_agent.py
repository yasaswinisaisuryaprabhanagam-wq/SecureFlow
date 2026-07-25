"""Test Agent service — orchestrates prompt building, LLM call, and parsing."""

from typing import Protocol

from app.agents.test_agent_parser import TestAgentParseError, parse_test_agent_output
from app.agents.test_agent_prompts import (
    TEST_AGENT_PROMPT_VERSION,
    build_test_agent_system_prompt,
    build_test_agent_user_prompt,
)
from app.agents.test_agent_schemas import TestAgentOutput


class TestLLMProvider(Protocol):
    """Protocol for Test Agent LLM providers."""

    async def generate_test_plan(self, system_prompt: str, user_prompt: str) -> str:
        """Generate a test plan response. Returns raw text."""
        ...


class TestAgentResult:
    """Result of a test agent run."""

    def __init__(
        self,
        success: bool,
        output: TestAgentOutput | None = None,
        error_message: str | None = None,
        prompt_version: str = TEST_AGENT_PROMPT_VERSION,
    ):
        self.success = success
        self.output = output
        self.error_message = error_message
        self.prompt_version = prompt_version


async def run_test_agent(
    provider: TestLLMProvider,
    project_name: str,
    project_description: str | None,
    planning_output: dict,
    design_output: dict,
    security_review_output: dict,
    development_plan_output: dict,
    code_review_output: dict,
    diff_summary: dict,
    diff_text_for_review: str,
) -> TestAgentResult:
    """Run the Test Agent end-to-end."""
    system_prompt = build_test_agent_system_prompt()
    user_prompt = build_test_agent_user_prompt(
        project_name, project_description,
        planning_output, design_output,
        security_review_output, development_plan_output,
        code_review_output,
        diff_summary, diff_text_for_review,
    )

    try:
        raw_response = await provider.generate_test_plan(system_prompt, user_prompt)
    except RuntimeError as e:
        return TestAgentResult(
            success=False,
            error_message=f"LLM provider error: {str(e)}",
        )

    try:
        output = parse_test_agent_output(raw_response)
    except TestAgentParseError as e:
        return TestAgentResult(
            success=False,
            error_message=f"Output parsing failed: {e.message}",
        )

    return TestAgentResult(success=True, output=output)
