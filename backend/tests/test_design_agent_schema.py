"""Tests for the Design Agent schema validation."""

import pytest
from pydantic import ValidationError

from app.agents.design_schemas import (
    ApiContract,
    ArchitectureOverview,
    Component,
    DataModel,
    DeploymentNotes,
    DesignAgentOutput,
    DevelopmentHandoff,
    Entity,
    EntityField,
    ErrorCase,
    ImplementationStep,
    SecurityDesign,
    QAStrategy,
    Threat,
    ThreatModel,
)


def _minimal_output(**overrides) -> dict:
    """Build a minimal valid DesignAgentOutput dict with optional overrides."""
    base = {
        "summary": "Design summary",
        "architecture_overview": {
            "style": "modular_monolith",
            "description": "Modular monolith",
            "key_decisions": [],
            "tradeoffs": [],
        },
        "components": [
            {
                "name": "Backend",
                "layer": "backend",
                "responsibility": "Handles logic",
                "inputs": [],
                "outputs": [],
                "dependencies": [],
            }
        ],
        "api_contracts": [],
        "data_model": {"entities": [], "migration_notes": []},
        "security_design": {
            "authentication": [],
            "authorization": [],
            "input_validation": [],
            "data_protection": [],
            "audit_logging": [],
            "secrets_management": [],
            "privacy": [],
        },
        "threat_model": {
            "assets": [],
            "trust_boundaries": [],
            "threats": [],
            "security_assumptions": [],
        },
        "implementation_plan": [
            {
                "step": 1,
                "title": "Step one",
                "description": "Do the first thing",
                "depends_on": [],
                "security_notes": [],
                "test_notes": [],
            }
        ],
        "testing_strategy": {
            "unit_tests": [],
            "integration_tests": [],
            "security_tests": [],
            "accessibility_tests": [],
            "manual_tests": [],
        },
        "deployment_notes": {
            "configuration": [],
            "database_migrations": [],
            "feature_flags": [],
            "rollback_plan": [],
            "monitoring": [],
        },
        "open_questions": [],
        "development_handoff": {
            "recommended_first_task": "Start coding",
            "files_likely_to_change": [],
            "sequence": [],
            "definition_of_done": [],
        },
    }
    base.update(overrides)
    return base


class TestDesignAgentOutput:
    def test_minimal_valid_output(self):
        data = _minimal_output()
        result = DesignAgentOutput.model_validate(data)
        assert result.summary == "Design summary"
        assert result.architecture_overview.style.value == "modular_monolith"
        assert len(result.components) == 1
        assert len(result.implementation_plan) == 1

    def test_empty_summary_rejected(self):
        data = _minimal_output(summary="")
        with pytest.raises(ValidationError):
            DesignAgentOutput.model_validate(data)

    def test_empty_components_rejected(self):
        data = _minimal_output(components=[])
        with pytest.raises(ValidationError):
            DesignAgentOutput.model_validate(data)

    def test_empty_implementation_plan_rejected(self):
        data = _minimal_output(implementation_plan=[])
        with pytest.raises(ValidationError):
            DesignAgentOutput.model_validate(data)

    def test_invalid_architecture_style_rejected(self):
        data = _minimal_output()
        data["architecture_overview"]["style"] = "invalid_style"
        with pytest.raises(ValidationError):
            DesignAgentOutput.model_validate(data)

    def test_invalid_component_layer_rejected(self):
        data = _minimal_output()
        data["components"] = [
            {"name": "X", "layer": "invalid_layer", "responsibility": "test"}
        ]
        with pytest.raises(ValidationError):
            DesignAgentOutput.model_validate(data)

    def test_invalid_http_method_rejected(self):
        data = _minimal_output()
        data["api_contracts"] = [
            {"method": "TRACE", "path": "/x", "purpose": "test"}
        ]
        with pytest.raises(ValidationError):
            DesignAgentOutput.model_validate(data)

    def test_invalid_threat_category_rejected(self):
        data = _minimal_output()
        data["threat_model"]["threats"] = [
            {"threat": "x", "category": "bad_cat", "impact": "high", "mitigation": "fix"}
        ]
        with pytest.raises(ValidationError):
            DesignAgentOutput.model_validate(data)

    def test_invalid_threat_impact_rejected(self):
        data = _minimal_output()
        data["threat_model"]["threats"] = [
            {"threat": "x", "category": "spoofing", "impact": "extreme", "mitigation": "fix"}
        ]
        with pytest.raises(ValidationError):
            DesignAgentOutput.model_validate(data)

    def test_negative_step_rejected(self):
        data = _minimal_output()
        data["implementation_plan"] = [
            {"step": 0, "title": "Step zero", "description": "Invalid"}
        ]
        with pytest.raises(ValidationError):
            DesignAgentOutput.model_validate(data)

    def test_all_architecture_styles_accepted(self):
        for style in ["monolith", "modular_monolith", "microservices", "serverless", "unknown"]:
            data = _minimal_output()
            data["architecture_overview"]["style"] = style
            result = DesignAgentOutput.model_validate(data)
            assert result.architecture_overview.style.value == style

    def test_all_component_layers_accepted(self):
        for layer in ["frontend", "backend", "database", "agent", "security", "deployment", "other"]:
            data = _minimal_output()
            data["components"] = [
                {"name": "C", "layer": layer, "responsibility": "test"}
            ]
            result = DesignAgentOutput.model_validate(data)
            assert result.components[0].layer.value == layer

    def test_full_output_with_all_sections(self):
        data = _minimal_output()
        data["api_contracts"] = [
            {
                "method": "POST",
                "path": "/api/items",
                "purpose": "Create item",
                "auth_required": True,
                "request_schema": {"name": "string"},
                "response_schema": {"id": "string"},
                "error_cases": [{"status_code": 400, "reason": "Invalid input"}],
            }
        ]
        data["data_model"]["entities"] = [
            {
                "name": "Item",
                "description": "Core entity",
                "fields": [
                    {"name": "id", "type": "UUID", "required": True, "sensitive": False, "notes": "PK"}
                ],
                "relationships": ["belongs to Project"],
            }
        ]
        data["threat_model"]["threats"] = [
            {
                "threat": "Unauthorized access",
                "category": "elevation_of_privilege",
                "impact": "critical",
                "mitigation": "RBAC",
            }
        ]
        data["open_questions"] = ["What is the scale target?"]
        result = DesignAgentOutput.model_validate(data)
        assert len(result.api_contracts) == 1
        assert result.api_contracts[0].method.value == "POST"
        assert len(result.data_model.entities) == 1
        assert result.data_model.entities[0].fields[0].sensitive is False
        assert len(result.threat_model.threats) == 1
        assert result.threat_model.threats[0].impact.value == "critical"
        assert len(result.open_questions) == 1

    def test_sensitive_entity_field(self):
        data = _minimal_output()
        data["data_model"]["entities"] = [
            {
                "name": "User",
                "description": "User entity",
                "fields": [
                    {"name": "password_hash", "type": "string", "required": True, "sensitive": True, "notes": "bcrypt"}
                ],
                "relationships": [],
            }
        ]
        result = DesignAgentOutput.model_validate(data)
        assert result.data_model.entities[0].fields[0].sensitive is True
