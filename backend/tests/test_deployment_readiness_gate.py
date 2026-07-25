"""Tests for deterministic Deployment Gate evaluation."""

import pytest

from app.agents.deployment_readiness_schemas import (
    ApprovalRequirements,
    BuildAndPackagePlan,
    DatabaseAndMigrationPlan,
    DeploymentFocusOutput,
    DeploymentReadinessAgentOutput,
    DeploymentReadinessSummary,
    EnvironmentConfiguration,
    MonitoringAndOperations,
    ReadinessFinding,
    ReleaseChecklistItem,
    ReleaseScope,
    RollbackPlan,
    ValidationPlan,
)
from app.deployment_readiness.gate import (
    DeploymentGateStatus,
    evaluate_deployment_gate,
)


def _minimal_output(**overrides) -> DeploymentReadinessAgentOutput:
    """Create a minimal valid output with optional overrides."""
    kwargs = {
        "summary": "Test summary",
        "deployment_readiness_summary": DeploymentReadinessSummary(
            status="ready_for_release_preparation",
            rationale="All good",
        ),
        "release_scope": ReleaseScope(target_environment="staging"),
        "deployment_focus": DeploymentFocusOutput(),
        "readiness_findings": [],
        "environment_configuration": EnvironmentConfiguration(),
        "database_and_migration_plan": DatabaseAndMigrationPlan(),
        "build_and_package_plan": BuildAndPackagePlan(),
        "validation_plan": ValidationPlan(),
        "rollback_plan": RollbackPlan(rollback_strategy="Revert"),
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


def test_no_findings_returns_ready():
    output = _minimal_output()
    result = evaluate_deployment_gate(output)
    assert result.status == DeploymentGateStatus.ready
    assert result.allows_approval is True


def test_blocker_finding_returns_blocked():
    output = _minimal_output(readiness_findings=[
        ReadinessFinding(
            id="DR-001", title="Critical blocker", category="environment_config",
            severity="blocker", evidence="Missing config", risk="App won't start",
            recommendation="Fix it",
        ),
    ])
    result = evaluate_deployment_gate(output)
    assert result.status == DeploymentGateStatus.blocked
    assert result.allows_approval is False


def test_high_required_finding_returns_changes_requested():
    output = _minimal_output(readiness_findings=[
        ReadinessFinding(
            id="DR-001", title="High finding", category="environment_config",
            severity="high", evidence="Missing env var", risk="Partial failure",
            recommendation="Set env var", required_before_deployment=True,
        ),
    ])
    result = evaluate_deployment_gate(output)
    assert result.status == DeploymentGateStatus.changes_requested


def test_medium_required_finding_returns_changes_requested():
    output = _minimal_output(readiness_findings=[
        ReadinessFinding(
            id="DR-001", title="Medium finding", category="secrets",
            severity="medium", evidence="Weak secret", risk="Security risk",
            recommendation="Rotate secret", required_before_deployment=True,
        ),
    ])
    result = evaluate_deployment_gate(output)
    assert result.status == DeploymentGateStatus.changes_requested


def test_high_not_required_returns_ready():
    output = _minimal_output(readiness_findings=[
        ReadinessFinding(
            id="DR-001", title="High but not required", category="monitoring",
            severity="high", evidence="No alerts configured", risk="Visibility gap",
            recommendation="Add alerts", required_before_deployment=False,
        ),
    ])
    result = evaluate_deployment_gate(output)
    assert result.status == DeploymentGateStatus.ready


def test_human_review_required_returns_needs_review():
    output = _minimal_output(
        approval_requirements=ApprovalRequirements(
            human_review_required=True,
        ),
    )
    result = evaluate_deployment_gate(output)
    assert result.status == DeploymentGateStatus.needs_human_review


def test_dba_review_needed_returns_needs_review():
    output = _minimal_output(
        database_and_migration_plan=DatabaseAndMigrationPlan(
            manual_dba_review_needed=True,
        ),
    )
    result = evaluate_deployment_gate(output)
    assert result.status == DeploymentGateStatus.needs_human_review


def test_incomplete_required_checklist_returns_changes_requested():
    output = _minimal_output(release_checklist=[
        ReleaseChecklistItem(
            id="RC-001", title="Missing instructions", category="pre_deploy",
            required=True, instructions=[],
        ),
    ])
    result = evaluate_deployment_gate(output)
    assert result.status == DeploymentGateStatus.changes_requested


def test_complete_required_checklist_returns_ready():
    output = _minimal_output(release_checklist=[
        ReleaseChecklistItem(
            id="RC-001", title="With instructions", category="pre_deploy",
            required=True, instructions=["Step 1"],
        ),
    ])
    result = evaluate_deployment_gate(output)
    assert result.status == DeploymentGateStatus.ready


def test_low_finding_returns_ready():
    output = _minimal_output(readiness_findings=[
        ReadinessFinding(
            id="DR-001", title="Low info", category="documentation",
            severity="low", evidence="Minor doc gap", risk="Low risk",
            recommendation="Update docs",
        ),
    ])
    result = evaluate_deployment_gate(output)
    assert result.status == DeploymentGateStatus.ready


def test_blocker_takes_priority_over_human_review():
    output = _minimal_output(
        readiness_findings=[
            ReadinessFinding(
                id="DR-001", title="Blocker", category="environment_config",
                severity="blocker", evidence="Critical", risk="Fatal",
                recommendation="Fix immediately",
            ),
        ],
        approval_requirements=ApprovalRequirements(human_review_required=True),
    )
    result = evaluate_deployment_gate(output)
    assert result.status == DeploymentGateStatus.blocked
