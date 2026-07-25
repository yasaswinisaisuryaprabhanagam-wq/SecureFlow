"""Pydantic schemas for Design Handoff Agent structured output."""

from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class ArchitectureStyle(str, Enum):
    monolith = "monolith"
    modular_monolith = "modular_monolith"
    microservices = "microservices"
    serverless = "serverless"
    unknown = "unknown"


class ComponentLayer(str, Enum):
    frontend = "frontend"
    backend = "backend"
    database = "database"
    agent = "agent"
    security = "security"
    deployment = "deployment"
    other = "other"


class HttpMethod(str, Enum):
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    PATCH = "PATCH"
    DELETE = "DELETE"


class ThreatCategory(str, Enum):
    spoofing = "spoofing"
    tampering = "tampering"
    repudiation = "repudiation"
    information_disclosure = "information_disclosure"
    denial_of_service = "denial_of_service"
    elevation_of_privilege = "elevation_of_privilege"
    other = "other"


class ThreatImpact(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


# --- Sub-models ---


class ArchitectureOverview(BaseModel):
    style: ArchitectureStyle
    description: str = Field(min_length=1, max_length=3000)
    key_decisions: list[str] = Field(default_factory=list)
    tradeoffs: list[str] = Field(default_factory=list)


class Component(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    layer: ComponentLayer
    responsibility: str = Field(min_length=1, max_length=1000)
    inputs: list[str] = Field(default_factory=list)
    outputs: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)


class ErrorCase(BaseModel):
    status_code: int
    reason: str = Field(min_length=1, max_length=500)


class ApiContract(BaseModel):
    method: HttpMethod
    path: str = Field(min_length=1, max_length=500)
    purpose: str = Field(min_length=1, max_length=500)
    auth_required: bool = True
    request_schema: dict[str, Any] = Field(default_factory=dict)
    response_schema: dict[str, Any] = Field(default_factory=dict)
    error_cases: list[ErrorCase] = Field(default_factory=list)


class EntityField(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    type: str = Field(min_length=1, max_length=100)
    required: bool = True
    sensitive: bool = False
    notes: str = Field(default="", max_length=500)


class Entity(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=1000)
    fields: list[EntityField] = Field(default_factory=list)
    relationships: list[str] = Field(default_factory=list)


class DataModel(BaseModel):
    entities: list[Entity] = Field(default_factory=list)
    migration_notes: list[str] = Field(default_factory=list)


class SecurityDesign(BaseModel):
    authentication: list[str] = Field(default_factory=list)
    authorization: list[str] = Field(default_factory=list)
    input_validation: list[str] = Field(default_factory=list)
    data_protection: list[str] = Field(default_factory=list)
    audit_logging: list[str] = Field(default_factory=list)
    secrets_management: list[str] = Field(default_factory=list)
    privacy: list[str] = Field(default_factory=list)


class Threat(BaseModel):
    threat: str = Field(min_length=1, max_length=500)
    category: ThreatCategory
    impact: ThreatImpact
    mitigation: str = Field(min_length=1, max_length=1000)


class ThreatModel(BaseModel):
    assets: list[str] = Field(default_factory=list)
    trust_boundaries: list[str] = Field(default_factory=list)
    threats: list[Threat] = Field(default_factory=list)
    security_assumptions: list[str] = Field(default_factory=list)


class ImplementationStep(BaseModel):
    step: int = Field(ge=1)
    title: str = Field(min_length=1, max_length=300)
    description: str = Field(min_length=1, max_length=2000)
    depends_on: list[int] = Field(default_factory=list)
    security_notes: list[str] = Field(default_factory=list)
    test_notes: list[str] = Field(default_factory=list)


class QAStrategy(BaseModel):
    unit_tests: list[str] = Field(default_factory=list)
    integration_tests: list[str] = Field(default_factory=list)
    security_tests: list[str] = Field(default_factory=list)
    accessibility_tests: list[str] = Field(default_factory=list)
    manual_tests: list[str] = Field(default_factory=list)


class DeploymentNotes(BaseModel):
    configuration: list[str] = Field(default_factory=list)
    database_migrations: list[str] = Field(default_factory=list)
    feature_flags: list[str] = Field(default_factory=list)
    rollback_plan: list[str] = Field(default_factory=list)
    monitoring: list[str] = Field(default_factory=list)


class DevelopmentHandoff(BaseModel):
    recommended_first_task: str = Field(min_length=1, max_length=500)
    files_likely_to_change: list[str] = Field(default_factory=list)
    sequence: list[str] = Field(default_factory=list)
    definition_of_done: list[str] = Field(default_factory=list)


class DesignAgentOutput(BaseModel):
    """Validated structured output from the Design Handoff Agent."""

    summary: str = Field(min_length=1, max_length=5000)
    architecture_overview: ArchitectureOverview
    components: list[Component] = Field(min_length=1)
    api_contracts: list[ApiContract] = Field(default_factory=list)
    data_model: DataModel
    security_design: SecurityDesign
    threat_model: ThreatModel
    implementation_plan: list[ImplementationStep] = Field(min_length=1)
    testing_strategy: QAStrategy
    deployment_notes: DeploymentNotes
    open_questions: list[str] = Field(default_factory=list)
    development_handoff: DevelopmentHandoff
