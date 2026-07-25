"""Pydantic schemas for Security Test Agent structured output."""

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class SecurityTestReadinessStatus(str, Enum):
    ready_for_security_test_authoring = "ready_for_security_test_authoring"
    conditional_ready = "conditional_ready"
    blocked = "blocked"
    needs_human_review = "needs_human_review"


class GapCategory(str, Enum):
    authentication = "authentication"
    authorization = "authorization"
    input_validation = "input_validation"
    data_protection = "data_protection"
    audit_logging = "audit_logging"
    secrets_management = "secrets_management"
    dependency_security = "dependency_security"
    api_security = "api_security"
    privacy = "privacy"
    deployment_security = "deployment_security"
    observability = "observability"
    other = "other"


class GapSeverity(str, Enum):
    blocker = "blocker"
    high = "high"
    medium = "medium"
    low = "low"
    info = "info"


class SecurityTestSuiteType(str, Enum):
    authentication = "authentication"
    authorization = "authorization"
    input_validation = "input_validation"
    data_protection = "data_protection"
    audit_logging = "audit_logging"
    secrets_management = "secrets_management"
    dependency_security = "dependency_security"
    api_security = "api_security"
    privacy = "privacy"
    abuse_case = "abuse_case"
    deployment_security = "deployment_security"
    manual = "manual"
    other = "other"


class SecurityTestPriority(str, Enum):
    critical = "critical"
    high = "high"
    medium = "medium"
    low = "low"


class SuggestedFileChangeType(str, Enum):
    create = "create"
    modify = "modify"
    no_change = "no_change"
    unknown = "unknown"


class RiskLevel(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


class CommandScope(str, Enum):
    focused = "focused"
    full = "full"
    manual = "manual"


class DependencyCommandScope(str, Enum):
    backend = "backend"
    frontend = "frontend"
    full = "full"
    manual = "manual"


class TraceabilitySource(str, Enum):
    security_requirement = "security_requirement"
    security_review_finding = "security_review_finding"
    code_review_finding = "code_review_finding"
    test_plan_case = "test_plan_case"
    changed_file = "changed_file"
    abuse_case = "abuse_case"


class CoverageStatus(str, Enum):
    planned = "planned"
    partial = "partial"
    missing = "missing"
    not_applicable = "not_applicable"


# --- Sub-models ---


class SecurityTestReadinessSummary(BaseModel):
    status: SecurityTestReadinessStatus
    rationale: str = Field(min_length=1, max_length=5000)
    required_inputs_verified: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    blockers: list[str] = Field(default_factory=list)


class SecurityTestScope(BaseModel):
    in_scope: list[str] = Field(default_factory=list)
    out_of_scope: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class SecurityFocus(BaseModel):
    changed_files: list[str] = Field(default_factory=list)
    authentication_focus: list[str] = Field(default_factory=list)
    authorization_focus: list[str] = Field(default_factory=list)
    input_validation_focus: list[str] = Field(default_factory=list)
    data_protection_focus: list[str] = Field(default_factory=list)
    audit_logging_focus: list[str] = Field(default_factory=list)
    secrets_and_config_focus: list[str] = Field(default_factory=list)
    dependency_security_focus: list[str] = Field(default_factory=list)
    api_security_focus: list[str] = Field(default_factory=list)
    privacy_focus: list[str] = Field(default_factory=list)
    deployment_security_focus: list[str] = Field(default_factory=list)
    not_covered_by_this_plan: list[str] = Field(default_factory=list)


class GapFinding(BaseModel):
    id: str = Field(min_length=1, max_length=20)
    title: str = Field(min_length=1, max_length=500)
    category: GapCategory
    severity: GapSeverity
    evidence: str = Field(min_length=1, max_length=2000)
    risk: str = Field(min_length=1, max_length=2000)
    recommendation: str = Field(min_length=1, max_length=2000)
    required_before_security_validation: bool = False


class SecurityTestCase(BaseModel):
    id: str = Field(min_length=1, max_length=20)
    title: str = Field(min_length=1, max_length=500)
    scenario: str = Field(min_length=1, max_length=2000)
    given: list[str] = Field(default_factory=list)
    when: list[str] = Field(default_factory=list)
    then: list[str] = Field(default_factory=list)
    assertions: list[str] = Field(default_factory=list)
    test_data: list[str] = Field(default_factory=list)
    mocks_or_fixtures: list[str] = Field(default_factory=list)
    maps_to_security_requirement: list[str] = Field(default_factory=list)
    maps_to_security_review_finding: list[str] = Field(default_factory=list)
    maps_to_code_review_finding: list[str] = Field(default_factory=list)
    maps_to_test_plan_case: list[str] = Field(default_factory=list)


class SecurityTestSuite(BaseModel):
    id: str = Field(min_length=1, max_length=20)
    name: str = Field(min_length=1, max_length=300)
    type: SecurityTestSuiteType
    priority: SecurityTestPriority
    target_area: str = Field(min_length=1, max_length=500)
    description: str = Field(min_length=1, max_length=2000)
    preconditions: list[str] = Field(default_factory=list)
    test_cases: list[SecurityTestCase] = Field(default_factory=list)


class AuthenticationTestPlan(BaseModel):
    missing_token_tests: list[str] = Field(default_factory=list)
    invalid_token_tests: list[str] = Field(default_factory=list)
    expired_token_tests: list[str] = Field(default_factory=list)
    inactive_user_tests: list[str] = Field(default_factory=list)
    session_boundary_tests: list[str] = Field(default_factory=list)


class AuthorizationTestPlan(BaseModel):
    ownership_tests: list[str] = Field(default_factory=list)
    cross_user_access_tests: list[str] = Field(default_factory=list)
    role_boundary_tests: list[str] = Field(default_factory=list)
    object_level_authorization_tests: list[str] = Field(default_factory=list)
    state_transition_authorization_tests: list[str] = Field(default_factory=list)


class InputValidationTestPlan(BaseModel):
    invalid_input_tests: list[str] = Field(default_factory=list)
    missing_required_field_tests: list[str] = Field(default_factory=list)
    invalid_enum_tests: list[str] = Field(default_factory=list)
    oversized_payload_tests: list[str] = Field(default_factory=list)
    malformed_json_tests: list[str] = Field(default_factory=list)
    injection_like_input_tests: list[str] = Field(default_factory=list)


class DataProtectionTestPlan(BaseModel):
    sensitive_response_field_checks: list[str] = Field(default_factory=list)
    error_message_safety_checks: list[str] = Field(default_factory=list)
    data_minimization_checks: list[str] = Field(default_factory=list)
    cross_user_data_leakage_checks: list[str] = Field(default_factory=list)


class AuditLoggingTestPlan(BaseModel):
    actions_that_must_emit_audit_logs: list[str] = Field(default_factory=list)
    metadata_safety_checks: list[str] = Field(default_factory=list)
    secret_redaction_checks: list[str] = Field(default_factory=list)
    cross_user_audit_visibility_tests: list[str] = Field(default_factory=list)


class SecretsAndConfigTestPlan(BaseModel):
    hardcoded_secret_checks: list[str] = Field(default_factory=list)
    env_config_checks: list[str] = Field(default_factory=list)
    frontend_secret_exposure_checks: list[str] = Field(default_factory=list)
    safe_failure_mode_checks: list[str] = Field(default_factory=list)


class DependencyCommand(BaseModel):
    command: str = Field(min_length=1, max_length=500)
    purpose: str = Field(min_length=1, max_length=500)
    scope: DependencyCommandScope
    when_to_run: str = Field(min_length=1, max_length=500)


class DependencySecurityTestPlan(BaseModel):
    recommended_dependency_commands: list[DependencyCommand] = Field(default_factory=list)
    dependency_review_notes: list[str] = Field(default_factory=list)
    known_limitations: list[str] = Field(default_factory=list)


class ApiSecurityTestPlan(BaseModel):
    safe_error_response_tests: list[str] = Field(default_factory=list)
    method_authorization_tests: list[str] = Field(default_factory=list)
    id_enumeration_tests: list[str] = Field(default_factory=list)
    rate_limit_or_abuse_notes: list[str] = Field(default_factory=list)


class PrivacyTestPlan(BaseModel):
    user_data_isolation_tests: list[str] = Field(default_factory=list)
    minimum_data_exposure_tests: list[str] = Field(default_factory=list)
    retention_or_deletion_notes: list[str] = Field(default_factory=list)


class DeploymentSecurityChecks(BaseModel):
    environment_variable_checks: list[str] = Field(default_factory=list)
    cors_checks: list[str] = Field(default_factory=list)
    migration_safety_checks: list[str] = Field(default_factory=list)
    rollback_security_checks: list[str] = Field(default_factory=list)
    monitoring_and_alerting_checks: list[str] = Field(default_factory=list)


class AbuseCase(BaseModel):
    id: str = Field(min_length=1, max_length=20)
    title: str = Field(min_length=1, max_length=500)
    attacker_goal: str = Field(min_length=1, max_length=1000)
    scenario: str = Field(min_length=1, max_length=2000)
    expected_control: str = Field(min_length=1, max_length=1000)
    recommended_test: str = Field(min_length=1, max_length=1000)
    priority: SecurityTestPriority


class SuggestedSecurityTestFile(BaseModel):
    path: str = Field(min_length=1, max_length=500)
    change_type: SuggestedFileChangeType
    purpose: str = Field(min_length=1, max_length=500)
    related_source_files: list[str] = Field(default_factory=list)
    risk_level: RiskLevel


class RecommendedSecurityCommand(BaseModel):
    command: str = Field(min_length=1, max_length=500)
    purpose: str = Field(min_length=1, max_length=500)
    scope: CommandScope
    when_to_run: str = Field(min_length=1, max_length=500)
    notes: str = Field(default="", max_length=1000)


class SecurityTraceabilityEntry(BaseModel):
    source: TraceabilitySource
    source_ref: str = Field(min_length=1, max_length=500)
    security_test_case_ids: list[str] = Field(default_factory=list)
    coverage_status: CoverageStatus


class RequiredBeforeSecurityValidation(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    reason: str = Field(min_length=1, max_length=1000)
    maps_to_gap_id: str = Field(default="", max_length=20)


class ManualSecurityValidation(BaseModel):
    id: str = Field(min_length=1, max_length=20)
    title: str = Field(min_length=1, max_length=500)
    steps: list[str] = Field(default_factory=list)
    expected_result: str = Field(min_length=1, max_length=1000)
    notes: list[str] = Field(default_factory=list)


class SecurityTestAgentOutput(BaseModel):
    """Validated structured output from the Security Test Agent."""

    summary: str = Field(min_length=1, max_length=5000)
    security_test_readiness_summary: SecurityTestReadinessSummary
    scope: SecurityTestScope
    security_focus: SecurityFocus
    gap_findings: list[GapFinding] = Field(default_factory=list)
    security_test_suites: list[SecurityTestSuite] = Field(default_factory=list)
    authentication_test_plan: AuthenticationTestPlan
    authorization_test_plan: AuthorizationTestPlan
    input_validation_test_plan: InputValidationTestPlan
    data_protection_test_plan: DataProtectionTestPlan
    audit_logging_test_plan: AuditLoggingTestPlan
    secrets_and_config_test_plan: SecretsAndConfigTestPlan
    dependency_security_test_plan: DependencySecurityTestPlan
    api_security_test_plan: ApiSecurityTestPlan
    privacy_test_plan: PrivacyTestPlan
    deployment_security_checks: DeploymentSecurityChecks
    abuse_cases: list[AbuseCase] = Field(default_factory=list)
    suggested_security_test_files: list[SuggestedSecurityTestFile] = Field(default_factory=list)
    recommended_security_commands: list[RecommendedSecurityCommand] = Field(default_factory=list)
    traceability_matrix: list[SecurityTraceabilityEntry] = Field(default_factory=list)
    required_before_security_validation: list[RequiredBeforeSecurityValidation] = Field(default_factory=list)
    manual_security_validation: list[ManualSecurityValidation] = Field(default_factory=list)
    human_review_notes: list[str] = Field(default_factory=list)
    open_questions: list[str] = Field(default_factory=list)
