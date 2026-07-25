"""SecureFlow backend configuration.

Loads settings from environment variables with sensible defaults for development.
"""

from pydantic_settings import BaseSettings


_INSECURE_SECRET_DEFAULTS = frozenset({
    "CHANGE_ME_TO_A_RANDOM_SECRET",
    "",
    "secret",
    "changeme",
    "change-me",
})


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    app_name: str = "secureflow-backend"
    app_version: str = "0.1.0"
    app_env: str = "development"
    debug: bool = False

    backend_host: str = "127.0.0.1"
    backend_port: int = 8000

    # Database
    database_url: str = "sqlite+aiosqlite:///./secureflow.db"

    # JWT
    jwt_secret_key: str = "CHANGE_ME_TO_A_RANDOM_SECRET"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 30

    # CORS
    cors_origins: list[str] = ["http://localhost:5173"]

    # LLM Provider
    llm_provider: str = "mock"
    llm_api_key: str = "change-me"
    llm_base_url: str = "http://localhost:11434/v1"
    llm_model: str = "llama3.2:1b"
    llm_timeout_seconds: int = 60
    planning_agent_prompt_version: str = "v1"
    design_agent_prompt_version: str = "v1"
    security_review_agent_prompt_version: str = "v1"
    development_agent_prompt_version: str = "v1"

    # Code Review Agent
    code_review_agent_prompt_version: str = "v1"
    code_review_max_diff_chars: int = 60000
    code_review_store_diff_text: bool = False

    # Test Agent
    test_agent_prompt_version: str = "v1"
    test_agent_max_diff_chars: int = 60000

    # Security Test Agent
    security_test_agent_prompt_version: str = "v1"
    security_test_agent_max_diff_chars: int = 60000

    # Deployment Readiness Agent
    deployment_readiness_agent_prompt_version: str = "v1"
    deployment_readiness_max_diff_chars: int = 60000

    # Orchestrator Agent
    orchestrator_agent_prompt_version: str = "v1"
    orchestrator_use_llm_guidance: bool = True

    # Agent Execution
    agent_execution_store_raw_diff: bool = False
    agent_execution_max_input_chars: int = 60000
    agent_execution_allow_autorun: bool = False

    # Observability
    observability_agent_prompt_version: str = "v1"
    observability_include_safe_summaries: bool = True
    observability_max_events_per_request: int = 100

    # Policy Engine
    policy_engine_version: str = "v1"
    policy_include_safe_summaries: bool = True
    policy_max_decision_explanations: int = 50
    policy_block_prompt_injection: bool = True
    policy_block_secret_like_inputs: bool = True

    # Release Governance
    release_governance_version: str = "v1"
    release_governance_include_safe_summaries: bool = True
    release_governance_max_decision_explanations: int = 50

    # Deployment Execution Governance
    deployment_execution_governance_version: str = "v1"
    deployment_execution_include_safe_summaries: bool = True
    deployment_execution_max_decision_explanations: int = 50
    deployment_execution_allow_autodeploy: bool = False

    # Operations Dashboard
    operations_dashboard_version: str = "v1"
    operations_dashboard_include_safe_summaries: bool = True
    operations_dashboard_max_report_explanations: int = 50
    operations_dashboard_export_enabled: bool = True

    # Hardening
    hardening_version: str = "v1"
    hardening_include_safe_summaries: bool = True
    hardening_max_explanations: int = 50
    hardening_enable_regr_checks: bool = True

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()

# --- Startup security guard ---
if (
    settings.app_env != "development"
    and settings.jwt_secret_key in _INSECURE_SECRET_DEFAULTS
):
    raise RuntimeError(
        "FATAL: JWT_SECRET_KEY is set to an insecure default. "
        "Set a strong random secret via the JWT_SECRET_KEY environment variable."
    )
