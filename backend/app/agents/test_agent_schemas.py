"""Pydantic schemas for Test Agent structured output."""

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class TestReadinessStatus(str, Enum):
    ready_for_test_authoring = "ready_for_test_authoring"
    conditional_ready = "conditional_ready"
    blocked = "blocked"
    needs_human_review = "needs_human_review"


class TestSuiteType(str, Enum):
    unit = "unit"
    api = "api"
    integration = "integration"
    authorization = "authorization"
    negative = "negative"
    audit = "audit"
    frontend = "frontend"
    accessibility = "accessibility"
    manual = "manual"
    other = "other"


class TestPriority(str, Enum):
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


class TraceabilitySource(str, Enum):
    acceptance_criterion = "acceptance_criterion"
    security_requirement = "security_requirement"
    code_review_finding = "code_review_finding"
    development_plan_item = "development_plan_item"
    changed_file = "changed_file"


class CoverageStatus(str, Enum):
    planned = "planned"
    partial = "partial"
    missing = "missing"
    not_applicable = "not_applicable"


# --- Sub-models ---


class TestReadinessSummary(BaseModel):
    status: TestReadinessStatus
    rationale: str = Field(min_length=1, max_length=3000)
    required_inputs_verified: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    blockers: list[str] = Field(default_factory=list)


class TestScope(BaseModel):
    in_scope: list[str] = Field(default_factory=list)
    out_of_scope: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class CoverageFocus(BaseModel):
    changed_files: list[str] = Field(default_factory=list)
    backend_focus: list[str] = Field(default_factory=list)
    frontend_focus: list[str] = Field(default_factory=list)
    api_focus: list[str] = Field(default_factory=list)
    database_focus: list[str] = Field(default_factory=list)
    security_focus: list[str] = Field(default_factory=list)
    audit_focus: list[str] = Field(default_factory=list)
    accessibility_focus: list[str] = Field(default_factory=list)
    not_covered_by_this_plan: list[str] = Field(default_factory=list)


class TestCase(BaseModel):
    id: str = Field(min_length=1, max_length=20)
    title: str = Field(min_length=1, max_length=500)
    scenario: str = Field(min_length=1, max_length=2000)
    given: list[str] = Field(default_factory=list)
    when: list[str] = Field(default_factory=list)
    then: list[str] = Field(default_factory=list)
    assertions: list[str] = Field(default_factory=list)
    test_data: list[str] = Field(default_factory=list)
    mocks_or_fixtures: list[str] = Field(default_factory=list)
    maps_to_acceptance_criteria: list[str] = Field(default_factory=list)
    maps_to_security_requirement: list[str] = Field(default_factory=list)
    maps_to_code_review_finding: list[str] = Field(default_factory=list)


class TestSuite(BaseModel):
    id: str = Field(min_length=1, max_length=20)
    name: str = Field(min_length=1, max_length=300)
    type: TestSuiteType
    priority: TestPriority
    target_area: str = Field(min_length=1, max_length=500)
    description: str = Field(min_length=1, max_length=2000)
    preconditions: list[str] = Field(default_factory=list)
    test_cases: list[TestCase] = Field(default_factory=list)


class AuthorizationTestPlan(BaseModel):
    ownership_tests: list[str] = Field(default_factory=list)
    missing_token_tests: list[str] = Field(default_factory=list)
    invalid_token_tests: list[str] = Field(default_factory=list)
    cross_user_access_tests: list[str] = Field(default_factory=list)
    role_boundary_tests: list[str] = Field(default_factory=list)


class NegativeTestPlan(BaseModel):
    invalid_input_tests: list[str] = Field(default_factory=list)
    missing_required_field_tests: list[str] = Field(default_factory=list)
    invalid_enum_tests: list[str] = Field(default_factory=list)
    oversized_payload_tests: list[str] = Field(default_factory=list)
    invalid_state_transition_tests: list[str] = Field(default_factory=list)


class AuditTestPlan(BaseModel):
    actions_that_must_emit_audit_logs: list[str] = Field(default_factory=list)
    metadata_safety_checks: list[str] = Field(default_factory=list)
    cross_user_audit_visibility_tests: list[str] = Field(default_factory=list)


class FrontendTestPlan(BaseModel):
    build_checks: list[str] = Field(default_factory=list)
    component_tests: list[str] = Field(default_factory=list)
    form_validation_tests: list[str] = Field(default_factory=list)
    routing_tests: list[str] = Field(default_factory=list)
    accessibility_checks: list[str] = Field(default_factory=list)
    manual_ui_checks: list[str] = Field(default_factory=list)


class SuggestedTestFile(BaseModel):
    path: str = Field(min_length=1, max_length=500)
    change_type: SuggestedFileChangeType
    purpose: str = Field(min_length=1, max_length=1000)
    related_source_files: list[str] = Field(default_factory=list)
    risk_level: RiskLevel


class RecommendedCommand(BaseModel):
    command: str = Field(min_length=1, max_length=500)
    purpose: str = Field(min_length=1, max_length=500)
    scope: CommandScope
    when_to_run: str = Field(min_length=1, max_length=500)


class TraceabilityEntry(BaseModel):
    source: TraceabilitySource
    source_ref: str = Field(min_length=1, max_length=500)
    test_case_ids: list[str] = Field(default_factory=list)
    coverage_status: CoverageStatus


class RequiredBeforeValidation(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    reason: str = Field(min_length=1, max_length=2000)
    maps_to_test_case_id: Optional[str] = Field(default=None, max_length=20)


class ManualSmokeTest(BaseModel):
    id: str = Field(min_length=1, max_length=20)
    title: str = Field(min_length=1, max_length=500)
    steps: list[str] = Field(default_factory=list)
    expected_result: str = Field(min_length=1, max_length=2000)


class TestAgentOutput(BaseModel):
    """Validated structured output from the Test Agent."""

    summary: str = Field(min_length=1, max_length=5000)
    test_readiness_summary: TestReadinessSummary
    scope: TestScope
    coverage_focus: CoverageFocus
    test_suites: list[TestSuite] = Field(default_factory=list)
    authorization_test_plan: AuthorizationTestPlan
    negative_test_plan: NegativeTestPlan
    audit_test_plan: AuditTestPlan
    frontend_test_plan: FrontendTestPlan
    suggested_test_files: list[SuggestedTestFile] = Field(default_factory=list)
    recommended_commands: list[RecommendedCommand] = Field(default_factory=list)
    traceability_matrix: list[TraceabilityEntry] = Field(default_factory=list)
    required_before_validation: list[RequiredBeforeValidation] = Field(default_factory=list)
    manual_smoke_tests: list[ManualSmokeTest] = Field(default_factory=list)
    human_review_notes: list[str] = Field(default_factory=list)
    open_questions: list[str] = Field(default_factory=list)
