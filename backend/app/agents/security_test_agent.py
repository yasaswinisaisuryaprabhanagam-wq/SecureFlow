"""Security Test Agent service — orchestrates prompt building, LLM call, and parsing."""

from typing import Protocol

from app.agents.security_test_parser import (
    SecurityTestAgentParseError,
    parse_security_test_agent_output,
)
from app.agents.security_test_prompts import (
    SECURITY_TEST_AGENT_PROMPT_VERSION,
    build_security_test_system_prompt,
    build_security_test_user_prompt,
)
from app.agents.security_test_schemas import SecurityTestAgentOutput


class SecurityTestLLMProvider(Protocol):
    """Protocol for Security Test Agent LLM providers."""

    async def generate_security_test_plan(
        self, system_prompt: str, user_prompt: str
    ) -> str:
        """Generate a security test plan response. Returns raw text."""
        ...


class SecurityTestAgentResult:
    """Result container for Security Test Agent execution."""

    def __init__(
        self,
        success: bool,
        output: SecurityTestAgentOutput | None = None,
        error_message: str | None = None,
        prompt_version: str = SECURITY_TEST_AGENT_PROMPT_VERSION,
    ):
        self.success = success
        self.output = output
        self.error_message = error_message
        self.prompt_version = prompt_version


async def run_security_test_agent(
    provider: SecurityTestLLMProvider,
    project_name: str,
    project_description: str | None,
    planning_output: dict,
    design_output: dict,
    security_review_output: dict,
    development_plan_output: dict,
    code_review_output: dict,
    test_plan_output: dict,
    diff_summary: dict,
    security_focus: dict,
) -> SecurityTestAgentResult:
    """Run the Security Test Agent to produce a security test plan."""
    system_prompt = build_security_test_system_prompt()
    user_prompt = build_security_test_user_prompt(
        project_name=project_name,
        project_description=project_description,
        planning_output=planning_output,
        design_output=design_output,
        security_review_output=security_review_output,
        development_plan_output=development_plan_output,
        code_review_output=code_review_output,
        test_plan_output=test_plan_output,
        diff_summary=diff_summary,
        security_focus=security_focus,
    )

    try:
        raw_response = await provider.generate_security_test_plan(
            system_prompt, user_prompt
        )
    except RuntimeError as e:
        return SecurityTestAgentResult(
            success=False, error_message=f"LLM provider error: {str(e)}"
        )

    try:
        output = parse_security_test_agent_output(raw_response)
    except SecurityTestAgentParseError as e:
        return SecurityTestAgentResult(
            success=False, error_message=f"Output parsing failed: {e.message}"
        )

    return SecurityTestAgentResult(success=True, output=output)
