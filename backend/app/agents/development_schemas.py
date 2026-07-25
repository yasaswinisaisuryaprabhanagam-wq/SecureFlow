"""Pydantic schemas for Development Agent structured output."""

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class ReadinessStatus(str, Enum):
    ready = "ready"
    conditional_ready = "conditional_ready"
    blocked = "blocked"
    needs_human_review = "needs_human_review"


class WorkItemType(str, Enum):
    backend = "backend"
    frontend = "frontend"
    database = "database"
    agent = "agent"
    test = "test"
    security = "security"
    docs = "docs"
    deployment = "deployment"
    other = "other"


class Complexity(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


class FileChangeType(str, Enum):
    create = "create"
    modify = "modify"
    delete = "delete"
    migration = "migration"
    test = "test"
    docs = "docs"
    config = "config"


class RiskLevel(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


class HttpMethod(str, Enum):
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    PATCH = "PATCH"
    DELETE = "DELETE"


# --- Sub-models ---


class ReadinessSummary(BaseModel):
    status: ReadinessStatus
    rationale: str = Field(min_length=1, max_length=3000)
    required_inputs_verified: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    blockers: list[str] = Field(default_factory=list)


class ImplementationScope(BaseModel):
    in_scope: list[str] = Field(default_factory=list)
    out_of_scope: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)


class WorkBreakdownItem(BaseModel):
    id: str = Field(min_length=1, max_length=20)
    title: str = Field(min_length=1, max_length=500)
    type: WorkItemType
    description: str = Field(min_length=1, max_length=2000)
    depends_on: list[str] = Field(default_factory=list)
    estimated_complexity: Complexity
    acceptance_criteria: list[str] = Field(default_factory=list)
    security_notes: list[str] = Field(default_factory=list)
    test_notes: list[str] = Field(default_factory=list)


class FileChangePlanItem(BaseModel):
    path: str = Field(min_length=1, max_length=500)
    change_type: FileChangeType
    purpose: str = Field(min_length=1, max_length=1000)
    risk_level: RiskLevel
    notes: list[str] = Field(default_factory=list)


class BackendPlan(BaseModel):
    models: list[str] = Field(default_factory=list)
    schemas: list[str] = Field(default_factory=list)
    services: list[str] = Field(default_factory=list)
    routers: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
    error_handling: list[str] = Field(default_factory=list)


class FrontendPlan(BaseModel):
    pages: list[str] = Field(default_factory=list)
    components: list[str] = Field(default_factory=list)
    api_clients: list[str] = Field(default_factory=list)
    routing: list[str] = Field(default_factory=list)
    state_management: list[str] = Field(default_factory=list)
    accessibility_notes: list[str] = Field(default_factory=list)


class ApiEndpointPlan(BaseModel):
    method: HttpMethod
    path: str = Field(min_length=1, max_length=500)
    purpose: str = Field(min_length=1, max_length=1000)
    auth_required: bool = True
    authorization_rule: str = Field(min_length=1, max_length=500)
    request_notes: list[str] = Field(default_factory=list)
    response_notes: list[str] = Field(default_factory=list)
    error_cases: list[str] = Field(default_factory=list)


class DatabasePlan(BaseModel):
    new_tables: list[str] = Field(default_factory=list)
    changed_tables: list[str] = Field(default_factory=list)
    relationships: list[str] = Field(default_factory=list)
    indexes: list[str] = Field(default_factory=list)
    migration_notes: list[str] = Field(default_factory=list)
    rollback_notes: list[str] = Field(default_factory=list)


class SecurityImplementationPlan(BaseModel):
    authentication: list[str] = Field(default_factory=list)
    authorization: list[str] = Field(default_factory=list)
    input_validation: list[str] = Field(default_factory=list)
    data_protection: list[str] = Field(default_factory=list)
    audit_logging: list[str] = Field(default_factory=list)
    secrets_management: list[str] = Field(default_factory=list)
    privacy: list[str] = Field(default_factory=list)
    security_review_findings_to_address: list[str] = Field(default_factory=list)


class QAPlan(BaseModel):
    unit_tests: list[str] = Field(default_factory=list)
    api_tests: list[str] = Field(default_factory=list)
    integration_tests: list[str] = Field(default_factory=list)
    authorization_tests: list[str] = Field(default_factory=list)
    negative_tests: list[str] = Field(default_factory=list)
    audit_tests: list[str] = Field(default_factory=list)
    frontend_build_checks: list[str] = Field(default_factory=list)
    manual_smoke_tests: list[str] = Field(default_factory=list)


class ImplementationStep(BaseModel):
    step: int = Field(ge=1)
    title: str = Field(min_length=1, max_length=500)
    description: str = Field(min_length=1, max_length=2000)
    commands_to_run: list[str] = Field(default_factory=list)
    validation: list[str] = Field(default_factory=list)
    rollback_notes: list[str] = Field(default_factory=list)


class DevelopmentAgentOutput(BaseModel):
    """Validated structured output from the Development Agent."""

    summary: str = Field(min_length=1, max_length=5000)
    readiness_summary: ReadinessSummary
    implementation_scope: ImplementationScope
    work_breakdown: list[WorkBreakdownItem] = Field(default_factory=list)
    file_change_plan: list[FileChangePlanItem] = Field(default_factory=list)
    backend_plan: BackendPlan
    frontend_plan: FrontendPlan
    api_plan: list[ApiEndpointPlan] = Field(default_factory=list)
    database_plan: DatabasePlan
    security_implementation_plan: SecurityImplementationPlan
    test_plan: QAPlan
    implementation_sequence: list[ImplementationStep] = Field(default_factory=list)
    review_checklist: list[str] = Field(default_factory=list)
    definition_of_done: list[str] = Field(default_factory=list)
    open_questions: list[str] = Field(default_factory=list)
    human_review_notes: list[str] = Field(default_factory=list)
