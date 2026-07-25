"""Tests for the Development Agent schema validation."""

import pytest
from pydantic import ValidationError

from app.agents.development_schemas import (
    ApiEndpointPlan,
    BackendPlan,
    DatabasePlan,
    DevelopmentAgentOutput,
    FileChangePlanItem,
    FrontendPlan,
    ImplementationScope,
    ImplementationStep,
    ReadinessSummary,
    SecurityImplementationPlan,
    QAPlan,
    WorkBreakdownItem,
)


def _minimal_output(**overrides) -> dict:
    base = {
        "summary": "Development plan summary",
        "readiness_summary": {
            "status": "ready",
            "rationale": "All prerequisites met",
            "required_inputs_verified": [],
            "warnings": [],
            "blockers": [],
        },
        "implementation_scope": {
            "in_scope": [],
            "out_of_scope": [],
            "assumptions": [],
            "constraints": [],
        },
        "work_breakdown": [],
        "file_change_plan": [],
        "backend_plan": {
            "models": [], "schemas": [], "services": [],
            "routers": [], "dependencies": [], "error_handling": [],
        },
        "frontend_plan": {
            "pages": [], "components": [], "api_clients": [],
            "routing": [], "state_management": [], "accessibility_notes": [],
        },
        "api_plan": [],
        "database_plan": {
            "new_tables": [], "changed_tables": [], "relationships": [],
            "indexes": [], "migration_notes": [], "rollback_notes": [],
        },
        "security_implementation_plan": {
            "authentication": [], "authorization": [], "input_validation": [],
            "data_protection": [], "audit_logging": [], "secrets_management": [],
            "privacy": [], "security_review_findings_to_address": [],
        },
        "test_plan": {
            "unit_tests": [], "api_tests": [], "integration_tests": [],
            "authorization_tests": [], "negative_tests": [], "audit_tests": [],
            "frontend_build_checks": [], "manual_smoke_tests": [],
        },
        "implementation_sequence": [],
        "review_checklist": [],
        "definition_of_done": [],
        "open_questions": [],
        "human_review_notes": [],
    }
    base.update(overrides)
    return base


class TestDevelopmentAgentOutput:
    def test_minimal_valid_output(self):
        data = _minimal_output()
        result = DevelopmentAgentOutput.model_validate(data)
        assert result.summary == "Development plan summary"
        assert result.readiness_summary.status.value == "ready"

    def test_empty_summary_rejected(self):
        data = _minimal_output(summary="")
        with pytest.raises(ValidationError):
            DevelopmentAgentOutput.model_validate(data)

    def test_missing_required_field_rejected(self):
        data = _minimal_output()
        del data["summary"]
        with pytest.raises(ValidationError):
            DevelopmentAgentOutput.model_validate(data)

    def test_invalid_readiness_status_rejected(self):
        data = _minimal_output()
        data["readiness_summary"]["status"] = "invalid"
        with pytest.raises(ValidationError):
            DevelopmentAgentOutput.model_validate(data)

    def test_valid_readiness_statuses(self):
        for st in ["ready", "conditional_ready", "blocked", "needs_human_review"]:
            data = _minimal_output()
            data["readiness_summary"]["status"] = st
            result = DevelopmentAgentOutput.model_validate(data)
            assert result.readiness_summary.status.value == st

    def test_invalid_work_item_type_rejected(self):
        data = _minimal_output()
        data["work_breakdown"] = [{
            "id": "DEV-001", "title": "Task", "type": "invalid_type",
            "description": "Desc", "estimated_complexity": "low",
        }]
        with pytest.raises(ValidationError):
            DevelopmentAgentOutput.model_validate(data)

    def test_valid_work_item_types(self):
        for wt in ["backend", "frontend", "database", "agent", "test", "security", "docs", "deployment", "other"]:
            data = _minimal_output()
            data["work_breakdown"] = [{
                "id": "DEV-001", "title": "Task", "type": wt,
                "description": "Desc", "estimated_complexity": "low",
            }]
            result = DevelopmentAgentOutput.model_validate(data)
            assert result.work_breakdown[0].type.value == wt

    def test_invalid_complexity_rejected(self):
        data = _minimal_output()
        data["work_breakdown"] = [{
            "id": "DEV-001", "title": "Task", "type": "backend",
            "description": "Desc", "estimated_complexity": "extreme",
        }]
        with pytest.raises(ValidationError):
            DevelopmentAgentOutput.model_validate(data)

    def test_invalid_file_change_type_rejected(self):
        data = _minimal_output()
        data["file_change_plan"] = [{
            "path": "file.py", "change_type": "invalid",
            "purpose": "Test", "risk_level": "low",
        }]
        with pytest.raises(ValidationError):
            DevelopmentAgentOutput.model_validate(data)

    def test_valid_file_change_types(self):
        for ct in ["create", "modify", "delete", "migration", "test", "docs", "config"]:
            data = _minimal_output()
            data["file_change_plan"] = [{
                "path": "file.py", "change_type": ct,
                "purpose": "Test", "risk_level": "low",
            }]
            result = DevelopmentAgentOutput.model_validate(data)
            assert result.file_change_plan[0].change_type.value == ct

    def test_invalid_risk_level_rejected(self):
        data = _minimal_output()
        data["file_change_plan"] = [{
            "path": "file.py", "change_type": "create",
            "purpose": "Test", "risk_level": "extreme",
        }]
        with pytest.raises(ValidationError):
            DevelopmentAgentOutput.model_validate(data)

    def test_invalid_http_method_rejected(self):
        data = _minimal_output()
        data["api_plan"] = [{
            "method": "INVALID", "path": "/api/test",
            "purpose": "Test", "authorization_rule": "owner",
        }]
        with pytest.raises(ValidationError):
            DevelopmentAgentOutput.model_validate(data)

    def test_valid_http_methods(self):
        for method in ["GET", "POST", "PUT", "PATCH", "DELETE"]:
            data = _minimal_output()
            data["api_plan"] = [{
                "method": method, "path": "/api/test",
                "purpose": "Test", "authorization_rule": "owner",
            }]
            result = DevelopmentAgentOutput.model_validate(data)
            assert result.api_plan[0].method.value == method

    def test_empty_required_strings_in_work_breakdown_rejected(self):
        data = _minimal_output()
        data["work_breakdown"] = [{
            "id": "DEV-001", "title": "", "type": "backend",
            "description": "Desc", "estimated_complexity": "low",
        }]
        with pytest.raises(ValidationError):
            DevelopmentAgentOutput.model_validate(data)

    def test_implementation_step_zero_rejected(self):
        data = _minimal_output()
        data["implementation_sequence"] = [{
            "step": 0, "title": "Step", "description": "Desc",
        }]
        with pytest.raises(ValidationError):
            DevelopmentAgentOutput.model_validate(data)

    def test_implementation_step_positive_accepted(self):
        data = _minimal_output()
        data["implementation_sequence"] = [{
            "step": 1, "title": "Step 1", "description": "First step",
        }]
        result = DevelopmentAgentOutput.model_validate(data)
        assert result.implementation_sequence[0].step == 1

    def test_full_output_with_all_sections(self):
        data = _minimal_output()
        data["work_breakdown"] = [{
            "id": "DEV-001", "title": "Create model", "type": "database",
            "description": "Add model", "estimated_complexity": "medium",
            "acceptance_criteria": ["Model created"],
            "security_notes": ["Owner ID server-set"],
            "test_notes": ["Unit test"],
        }]
        data["file_change_plan"] = [{
            "path": "models.py", "change_type": "modify",
            "purpose": "Add model", "risk_level": "medium",
        }]
        data["api_plan"] = [{
            "method": "POST", "path": "/api/test",
            "purpose": "Generate", "authorization_rule": "project owner",
        }]
        data["implementation_sequence"] = [{
            "step": 1, "title": "Step 1", "description": "First step",
        }]
        data["review_checklist"] = ["Check auth"]
        data["definition_of_done"] = ["Tests pass"]
        result = DevelopmentAgentOutput.model_validate(data)
        assert len(result.work_breakdown) == 1
        assert len(result.file_change_plan) == 1
        assert len(result.api_plan) == 1
        assert len(result.implementation_sequence) == 1
