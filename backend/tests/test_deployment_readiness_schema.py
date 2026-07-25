"""Tests for Deployment Readiness Agent schema validation."""

import pytest

from app.agents.deployment_readiness_schemas import (
    ApprovalRequirements,
    BuildAndPackagePlan,
    DatabaseAndMigrationPlan,
    DeploymentFocusOutput,
    DeploymentReadinessAgentOutput,
    DeploymentReadinessSummary,
    DeploymentSequenceStep,
    DeploymentTraceabilityEntry,
    EnvironmentConfiguration,
    EnvironmentVariable,
    MonitoringAndOperations,
    ReadinessFinding,
    ReleaseChecklistItem,
    ReleaseScope,
    RequiredBeforeDeployment,
    RollbackPlan,
    ValidationPlan,
)


def _minimal_output(**overrides) -> DeploymentReadinessAgentOutput:
    """Create a minimal valid output with optional overrides."""
    kwargs = {
        "summary": "Deployment readiness summary",
        "deployment_readiness_summary": DeploymentReadinessSummary(
            status="ready_for_release_preparation",
            rationale="All approved",
        ),
        "release_scope": ReleaseScope(target_environment="staging"),
        "deployment_focus": DeploymentFocusOutput(),
        "readiness_findings": [],
        "environment_configuration": EnvironmentConfiguration(),
        "database_and_migration_plan": DatabaseAndMigrationPlan(),
        "build_and_package_plan": BuildAndPackagePlan(),
        "validation_plan": ValidationPlan(),
        "rollback_plan": RollbackPlan(rollback_strategy="Revert to previous version"),
        "monitoring_and_operations": MonitoringAndOperations(),
        "release_checklist": [],
        "deployment_sequence": [],
        "approval_requirements": ApprovalRequirements(),
        "traceability_matrix": [],
        "required_before_deployment": [],
        "manual_release_manager_notes": [],
        "human_review_notes": [],
        "open_questions": [],
    }
    kwargs.update(overrides)
    return DeploymentReadinessAgentOutput(**kwargs)


def test_minimal_output_valid():
    output = _minimal_output()
    assert output.summary == "Deployment readiness summary"
    assert output.deployment_readiness_summary.status == "ready_for_release_preparation"


def test_roundtrip_json():
    output = _minimal_output()
    json_str = output.model_dump_json()
    parsed = DeploymentReadinessAgentOutput.model_validate_json(json_str)
    assert parsed.summary == output.summary


def test_readiness_finding_fields():
    finding = ReadinessFinding(
        id="DR-001",
        title="Missing env var",
        category="environment_config",
        severity="high",
        evidence="JWT_SECRET_KEY not set",
        risk="Service will not start",
        recommendation="Set JWT_SECRET_KEY in environment",
        required_before_deployment=True,
    )
    assert finding.required_before_deployment is True
    assert finding.severity == "high"


def test_deployment_sequence_step():
    step = DeploymentSequenceStep(
        step=1,
        title="Deploy backend",
        description="Deploy new backend version",
        manual_or_automated="automated",
    )
    assert step.step == 1
    assert step.manual_or_automated == "automated"


def test_environment_variable_model():
    var = EnvironmentVariable(
        name="DATABASE_URL",
        purpose="Database connection string",
        secret=True,
        required=True,
    )
    assert var.secret is True
    assert var.required is True


def test_release_checklist_item():
    item = ReleaseChecklistItem(
        id="RC-001",
        title="Run tests",
        category="pre_deploy",
        required=True,
    )
    assert item.required is True
    assert item.category == "pre_deploy"


def test_traceability_entry():
    entry = DeploymentTraceabilityEntry(
        source="code_review",
        source_ref="CR passed",
        deployment_check_ids=["RC-001"],
        coverage_status="planned",
    )
    assert entry.source == "code_review"


def test_empty_summary_rejected():
    with pytest.raises(Exception):
        _minimal_output(summary="")


def test_approval_requirements():
    req = ApprovalRequirements(
        required_approvals=["Tech Lead"],
        human_review_required=True,
    )
    assert req.human_review_required is True


def test_rollback_plan():
    plan = RollbackPlan(
        rollback_strategy="Revert to previous version",
        rollback_steps=["Stop service", "Revert", "Restart"],
    )
    assert len(plan.rollback_steps) == 3


def test_database_migration_plan():
    plan = DatabaseAndMigrationPlan(
        migration_required=True,
        manual_dba_review_needed=True,
    )
    assert plan.migration_required is True
    assert plan.manual_dba_review_needed is True
