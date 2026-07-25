"""Pydantic schemas for Deployment Readiness Agent structured output."""

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class DeploymentReadinessStatus(str, Enum):
    ready_for_release_preparation = "ready_for_release_preparation"
    conditional_ready = "conditional_ready"
    blocked = "blocked"
    needs_human_review = "needs_human_review"


class TargetEnvironment(str, Enum):
    local = "local"
    development = "development"
    staging = "staging"
    production = "production"
    unknown = "unknown"


class ReadinessFindingCategory(str, Enum):
    environment_config = "environment_config"
    secrets = "secrets"
    database_migration = "database_migration"
    build_package = "build_package"
    test_validation = "test_validation"
    security_validation = "security_validation"
    rollback = "rollback"
    monitoring = "monitoring"
    logging = "logging"
    cors_networking = "cors_networking"
    performance = "performance"
    operational_risk = "operational_risk"
    documentation = "documentation"
    human_approval = "human_approval"
    other = "other"


class ReadinessFindingSeverity(str, Enum):
    blocker = "blocker"
    high = "high"
    medium = "medium"
    low = "low"
    info = "info"


class CommandScope(str, Enum):
    backend = "backend"
    frontend = "frontend"
    full = "full"
    manual = "manual"


class ValidationCommandScope(str, Enum):
    focused = "focused"
    full = "full"
    manual = "manual"


class ReleaseChecklistCategory(str, Enum):
    pre_deploy = "pre_deploy"
    deploy = "deploy"
    post_deploy = "post_deploy"
    rollback = "rollback"
    communication = "communication"
    approval = "approval"
    other = "other"


class ManualOrAutomated(str, Enum):
    manual = "manual"
    automated = "automated"
    unknown = "unknown"


class DeploymentTraceabilitySource(str, Enum):
    security_test_plan = "security_test_plan"
    test_plan = "test_plan"
    code_review = "code_review"
    development_plan = "development_plan"
    security_review = "security_review"
    design_artifact = "design_artifact"
    planning_draft = "planning_draft"
    changed_file = "changed_file"
    readiness_finding = "readiness_finding"


class CoverageStatus(str, Enum):
    planned = "planned"
    partial = "partial"
    missing = "missing"
    not_applicable = "not_applicable"


# --- Sub-models ---


class DeploymentReadinessSummary(BaseModel):
    status: DeploymentReadinessStatus
    rationale: str = Field(min_length=1, max_length=5000)
    required_inputs_verified: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    blockers: list[str] = Field(default_factory=list)


class ReleaseScope(BaseModel):
    target_environment: TargetEnvironment
    in_scope: list[str] = Field(default_factory=list)
    out_of_scope: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    release_notes: list[str] = Field(default_factory=list)


class DeploymentFocusOutput(BaseModel):
    changed_files: list[str] = Field(default_factory=list)
    backend_focus: list[str] = Field(default_factory=list)
    frontend_focus: list[str] = Field(default_factory=list)
    database_migration_focus: list[str] = Field(default_factory=list)
    configuration_focus: list[str] = Field(default_factory=list)
    secrets_focus: list[str] = Field(default_factory=list)
    cors_networking_focus: list[str] = Field(default_factory=list)
    health_check_focus: list[str] = Field(default_factory=list)
    monitoring_focus: list[str] = Field(default_factory=list)
    rollback_focus: list[str] = Field(default_factory=list)
    operational_risk_focus: list[str] = Field(default_factory=list)
    not_covered_by_this_plan: list[str] = Field(default_factory=list)


class ReadinessFinding(BaseModel):
    id: str = Field(min_length=1, max_length=20)
    title: str = Field(min_length=1, max_length=500)
    category: ReadinessFindingCategory
    severity: ReadinessFindingSeverity
    evidence: str = Field(min_length=1, max_length=2000)
    risk: str = Field(min_length=1, max_length=2000)
    recommendation: str = Field(min_length=1, max_length=2000)
    required_before_deployment: bool = False


class EnvironmentVariable(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    purpose: str = Field(min_length=1, max_length=500)
    secret: bool = False
    required: bool = True
    validation_notes: list[str] = Field(default_factory=list)


class EnvironmentConfiguration(BaseModel):
    required_environment_variables: list[EnvironmentVariable] = Field(default_factory=list)
    configuration_checks: list[str] = Field(default_factory=list)
    secret_handling_checks: list[str] = Field(default_factory=list)
    frontend_runtime_config_checks: list[str] = Field(default_factory=list)
    backend_runtime_config_checks: list[str] = Field(default_factory=list)


class DatabaseAndMigrationPlan(BaseModel):
    migration_required: bool = False
    migration_checks: list[str] = Field(default_factory=list)
    data_integrity_checks: list[str] = Field(default_factory=list)
    backward_compatibility_checks: list[str] = Field(default_factory=list)
    rollback_migration_notes: list[str] = Field(default_factory=list)
    manual_dba_review_needed: bool = False


class RecommendedCommand(BaseModel):
    command: str = Field(min_length=1, max_length=500)
    purpose: str = Field(min_length=1, max_length=500)
    scope: CommandScope
    when_to_run: str = Field(min_length=1, max_length=500)
    notes: str = Field(default="", max_length=1000)


class BuildAndPackagePlan(BaseModel):
    backend_build_checks: list[str] = Field(default_factory=list)
    frontend_build_checks: list[str] = Field(default_factory=list)
    container_or_package_notes: list[str] = Field(default_factory=list)
    artifact_versioning_notes: list[str] = Field(default_factory=list)
    recommended_commands: list[RecommendedCommand] = Field(default_factory=list)


class ValidationCommand(BaseModel):
    command: str = Field(min_length=1, max_length=500)
    purpose: str = Field(min_length=1, max_length=500)
    scope: ValidationCommandScope
    when_to_run: str = Field(min_length=1, max_length=500)
    notes: str = Field(default="", max_length=1000)


class SecurityCommand(BaseModel):
    command: str = Field(min_length=1, max_length=500)
    purpose: str = Field(min_length=1, max_length=500)
    scope: CommandScope
    when_to_run: str = Field(min_length=1, max_length=500)
    notes: str = Field(default="", max_length=1000)


class ValidationPlan(BaseModel):
    required_test_commands: list[ValidationCommand] = Field(default_factory=list)
    required_security_commands: list[SecurityCommand] = Field(default_factory=list)
    manual_validation_steps: list[str] = Field(default_factory=list)
    acceptance_validation_steps: list[str] = Field(default_factory=list)
    security_validation_steps: list[str] = Field(default_factory=list)


class RollbackPlan(BaseModel):
    rollback_strategy: str = Field(min_length=1, max_length=2000)
    rollback_steps: list[str] = Field(default_factory=list)
    data_rollback_notes: list[str] = Field(default_factory=list)
    feature_flag_or_toggle_notes: list[str] = Field(default_factory=list)
    rollback_validation_steps: list[str] = Field(default_factory=list)
    rollback_owner_notes: list[str] = Field(default_factory=list)


class MonitoringAndOperations(BaseModel):
    health_checks: list[str] = Field(default_factory=list)
    logs_to_monitor: list[str] = Field(default_factory=list)
    metrics_to_monitor: list[str] = Field(default_factory=list)
    alerts_to_configure: list[str] = Field(default_factory=list)
    dashboards_or_views: list[str] = Field(default_factory=list)
    post_deployment_observation_window: str = Field(default="", max_length=500)


class ReleaseChecklistItem(BaseModel):
    id: str = Field(min_length=1, max_length=20)
    title: str = Field(min_length=1, max_length=500)
    category: ReleaseChecklistCategory
    required: bool = True
    owner_role: str = Field(default="", max_length=200)
    instructions: list[str] = Field(default_factory=list)
    evidence_to_collect: list[str] = Field(default_factory=list)


class DeploymentSequenceStep(BaseModel):
    step: int = Field(ge=1)
    title: str = Field(min_length=1, max_length=500)
    description: str = Field(min_length=1, max_length=2000)
    manual_or_automated: ManualOrAutomated
    commands_or_actions: list[str] = Field(default_factory=list)
    validation: list[str] = Field(default_factory=list)
    rollback_if_failed: list[str] = Field(default_factory=list)


class ApprovalRequirements(BaseModel):
    required_approvals: list[str] = Field(default_factory=list)
    human_review_required: bool = False
    approval_notes: list[str] = Field(default_factory=list)


class DeploymentTraceabilityEntry(BaseModel):
    source: DeploymentTraceabilitySource
    source_ref: str = Field(min_length=1, max_length=500)
    deployment_check_ids: list[str] = Field(default_factory=list)
    coverage_status: CoverageStatus


class RequiredBeforeDeployment(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    reason: str = Field(min_length=1, max_length=1000)
    maps_to_finding_id: str = Field(default="", max_length=20)


class DeploymentReadinessAgentOutput(BaseModel):
    """Validated structured output from the Deployment Readiness Agent."""

    summary: str = Field(min_length=1, max_length=5000)
    deployment_readiness_summary: DeploymentReadinessSummary
    release_scope: ReleaseScope
    deployment_focus: DeploymentFocusOutput
    readiness_findings: list[ReadinessFinding] = Field(default_factory=list)
    environment_configuration: EnvironmentConfiguration
    database_and_migration_plan: DatabaseAndMigrationPlan
    build_and_package_plan: BuildAndPackagePlan
    validation_plan: ValidationPlan
    rollback_plan: RollbackPlan
    monitoring_and_operations: MonitoringAndOperations
    release_checklist: list[ReleaseChecklistItem] = Field(default_factory=list)
    deployment_sequence: list[DeploymentSequenceStep] = Field(default_factory=list)
    approval_requirements: ApprovalRequirements
    traceability_matrix: list[DeploymentTraceabilityEntry] = Field(default_factory=list)
    required_before_deployment: list[RequiredBeforeDeployment] = Field(default_factory=list)
    manual_release_manager_notes: list[str] = Field(default_factory=list)
    human_review_notes: list[str] = Field(default_factory=list)
    open_questions: list[str] = Field(default_factory=list)
