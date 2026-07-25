"""LLM provider abstraction for SecureFlow agents."""

import json
from typing import Protocol

from app.agents.planning_schemas import (
    DesignHandoff,
    Epic,
    Persona,
    PlanningAgentOutput,
    Risk,
    SecurityConsiderations,
    Story,
    StorySecurityRequirement,
)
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
from app.agents.security_review_schemas import (
    ChecklistItem,
    Finding,
    RequiredAction,
    ReviewScope,
    RiskAssessment,
    SecurityChecklist,
    SecurityReviewAgentOutput,
    SecurityTestPlan,
)


class PlanningLLMProvider(Protocol):
    """Protocol for Planning Agent LLM providers."""

    async def generate_plan(self, system_prompt: str, user_prompt: str) -> str:
        """Generate a planning response. Returns raw text."""
        ...


class MockPlanningLLMProvider:
    """Mock provider for tests and local development without an LLM."""

    async def generate_plan(self, system_prompt: str, user_prompt: str) -> str:
        """Return a valid deterministic planning output as JSON."""
        output = PlanningAgentOutput(
            summary="Structured plan for the requested feature. This is a mock-generated plan for development and testing purposes.",
            goals=["Deliver the requested feature securely", "Provide clear acceptance criteria"],
            non_goals=["Production deployment in this iteration"],
            personas=[
                Persona(
                    name="Developer",
                    description="A software developer building and maintaining the system",
                    primary_needs=["Clear requirements", "Security guidelines"],
                )
            ],
            assumptions=["Team has access to required infrastructure", "Standard web stack is acceptable"],
            risks=[
                Risk(
                    risk="Scope creep from ambiguous requirements",
                    impact="medium",
                    mitigation="Define clear acceptance criteria upfront",
                )
            ],
            security_considerations=SecurityConsiderations(
                sensitive_data=["User credentials", "Personal information"],
                roles=["Authenticated user", "Project owner"],
                authorization_boundaries=["Users can only access their own projects"],
                abuse_cases=["Unauthorized data access", "Injection attacks"],
                audit_requirements=["Log all state-changing operations"],
                privacy_concerns=["Minimize personal data collection"],
                security_acceptance_criteria=["All endpoints require authentication"],
            ),
            epics=[
                Epic(
                    title="Core Feature Implementation",
                    description="Implement the primary feature as described in the idea",
                    stories=[
                        Story(
                            title="Basic feature setup",
                            user_story="As a developer, I want to implement the core feature, so that users can benefit from it",
                            acceptance_criteria=[
                                "Feature is accessible to authenticated users",
                                "Feature validates all inputs",
                            ],
                            security_requirements=[
                                StorySecurityRequirement(
                                    category="authentication",
                                    requirement="All endpoints require valid JWT token",
                                ),
                                StorySecurityRequirement(
                                    category="input_validation",
                                    requirement="All user inputs are validated and sanitized",
                                ),
                            ],
                            suggested_tasks=["Design API schema", "Implement backend", "Add tests"],
                        )
                    ],
                )
            ],
            open_questions=["What is the expected scale?", "Are there integration requirements?"],
            design_handoff=DesignHandoff(
                context="This plan outlines the feature requirements and security considerations for the design phase.",
                important_decisions_needed=["Technology stack choices", "Data storage approach"],
                suggested_architecture_topics=["API design", "Authentication flow"],
                data_model_notes=["Consider normalized relational schema"],
                api_notes=["RESTful endpoints with proper status codes"],
                security_design_focus=["Input validation", "Authorization checks"],
            ),
        )
        return json.dumps(output.model_dump(), indent=2)


class OpenAICompatiblePlanningLLMProvider:
    """Provider for OpenAI-compatible APIs (OpenAI, Ollama, etc.)."""

    def __init__(self, base_url: str, api_key: str, model: str, timeout: int = 60):
        self._base_url = base_url
        self._api_key = api_key
        self._model = model
        self._timeout = timeout

    async def generate_plan(self, system_prompt: str, user_prompt: str) -> str:
        """Call an OpenAI-compatible chat completions endpoint."""
        import httpx

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._api_key}",
        }
        payload = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.3,
        }

        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.post(
                    f"{self._base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
                return data["choices"][0]["message"]["content"]
        except httpx.TimeoutException:
            raise RuntimeError("LLM request timed out")
        except httpx.HTTPStatusError as e:
            raise RuntimeError(f"LLM request failed with status {e.response.status_code}")
        except (KeyError, IndexError):
            raise RuntimeError("Unexpected LLM response format")
        except Exception:
            raise RuntimeError("LLM request failed")


class MockDesignLLMProvider:
    """Mock provider for design agent tests and local development."""

    async def generate_design(self, system_prompt: str, user_prompt: str) -> str:
        """Return a valid deterministic design output as JSON."""
        output = DesignAgentOutput(
            summary="Technical design for the requested feature based on the approved planning document.",
            architecture_overview=ArchitectureOverview(
                style="modular_monolith",
                description="A modular monolith with clear module boundaries",
                key_decisions=["Use FastAPI for backend", "React for frontend"],
                tradeoffs=["Simplicity over scalability at this stage"],
            ),
            components=[
                Component(
                    name="API Layer",
                    layer="backend",
                    responsibility="Handle HTTP requests and route to services",
                    inputs=["HTTP requests"],
                    outputs=["JSON responses"],
                    dependencies=["Service layer"],
                ),
                Component(
                    name="Frontend App",
                    layer="frontend",
                    responsibility="User interface",
                    inputs=["User interactions"],
                    outputs=["API calls"],
                    dependencies=["API Layer"],
                ),
            ],
            api_contracts=[
                ApiContract(
                    method="POST",
                    path="/api/resource",
                    purpose="Create a new resource",
                    auth_required=True,
                    request_schema={"name": "string"},
                    response_schema={"id": "string", "name": "string"},
                    error_cases=[ErrorCase(status_code=400, reason="Invalid input")],
                ),
            ],
            data_model=DataModel(
                entities=[
                    Entity(
                        name="Resource",
                        description="Core resource entity",
                        fields=[
                            EntityField(name="id", type="UUID", required=True, sensitive=False, notes="Primary key"),
                            EntityField(name="name", type="string", required=True, sensitive=False, notes=""),
                        ],
                        relationships=["belongs to Project"],
                    ),
                ],
                migration_notes=["Add resource table with FK to projects"],
            ),
            security_design=SecurityDesign(
                authentication=["JWT bearer tokens required"],
                authorization=["Resource-level ownership checks"],
                input_validation=["Pydantic schema validation on all inputs"],
                data_protection=["Sensitive fields encrypted at rest"],
                audit_logging=["Log all state-changing operations"],
                secrets_management=["API keys in environment variables only"],
                privacy=["Minimize PII collection"],
            ),
            threat_model=ThreatModel(
                assets=["User data", "Project data"],
                trust_boundaries=["API boundary", "Database boundary"],
                threats=[
                    Threat(
                        threat="Unauthorized access to resources",
                        category="elevation_of_privilege",
                        impact="high",
                        mitigation="Enforce ownership checks on all endpoints",
                    ),
                ],
                security_assumptions=["TLS in production"],
            ),
            implementation_plan=[
                ImplementationStep(
                    step=1,
                    title="Backend data model and service",
                    description="Create SQLAlchemy model and service layer",
                    depends_on=[],
                    security_notes=["Add ownership field"],
                    test_notes=["Unit test service layer"],
                ),
                ImplementationStep(
                    step=2,
                    title="API endpoints",
                    description="Create FastAPI router with CRUD endpoints",
                    depends_on=[1],
                    security_notes=["Auth middleware on all routes"],
                    test_notes=["Integration test all endpoints"],
                ),
            ],
            testing_strategy=QAStrategy(
                unit_tests=["Service layer tests"],
                integration_tests=["API endpoint tests"],
                security_tests=["Cross-user access tests"],
                accessibility_tests=["Form label tests"],
                manual_tests=["End-to-end smoke test"],
            ),
            deployment_notes=DeploymentNotes(
                configuration=["Set environment variables"],
                database_migrations=["Run table creation"],
                feature_flags=[],
                rollback_plan=["Revert to previous version"],
                monitoring=["Health check endpoint"],
            ),
            open_questions=["What is the expected user volume?"],
            development_handoff=DevelopmentHandoff(
                recommended_first_task="Create the data model",
                files_likely_to_change=["models.py", "router.py", "service.py"],
                sequence=["Model", "Service", "Router", "Tests", "Frontend"],
                definition_of_done=["All tests pass", "Frontend build succeeds"],
            ),
        )
        return json.dumps(output.model_dump(), indent=2)


class OpenAICompatibleDesignLLMProvider:
    """Provider for Design Agent using OpenAI-compatible APIs."""

    def __init__(self, base_url: str, api_key: str, model: str, timeout: int = 60):
        self._base_url = base_url
        self._api_key = api_key
        self._model = model
        self._timeout = timeout

    async def generate_design(self, system_prompt: str, user_prompt: str) -> str:
        """Call an OpenAI-compatible chat completions endpoint."""
        import httpx

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._api_key}",
        }
        payload = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.3,
        }

        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.post(
                    f"{self._base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
                return data["choices"][0]["message"]["content"]
        except httpx.TimeoutException:
            raise RuntimeError("LLM request timed out")
        except httpx.HTTPStatusError as e:
            raise RuntimeError(f"LLM request failed with status {e.response.status_code}")
        except (KeyError, IndexError):
            raise RuntimeError("Unexpected LLM response format")
        except Exception:
            raise RuntimeError("LLM request failed")


class MockSecurityReviewLLMProvider:
    """Mock provider for security review agent tests and local development."""

    async def generate_security_review(self, system_prompt: str, user_prompt: str) -> str:
        """Return a valid deterministic security review output as JSON."""
        output = SecurityReviewAgentOutput(
            summary="Security design review completed. The design demonstrates good security foundations with some areas requiring attention before development.",
            review_scope=ReviewScope(
                project_context_reviewed=True,
                planning_context_reviewed=True,
                design_artifact_reviewed=True,
                notes=["Reviewed architecture, API contracts, data model, and security design sections"],
            ),
            risk_assessment=RiskAssessment(
                overall_risk="medium",
                rationale="The design includes authentication and authorization but has gaps in input validation specifics and secrets rotation strategy.",
                top_risks=["Insufficient input validation details", "No secrets rotation plan"],
            ),
            findings=[
                Finding(
                    id="SEC-001",
                    title="Input validation rules not fully specified",
                    category="input_validation",
                    severity="medium",
                    affected_area="API Layer - request handling",
                    evidence="The design mentions Pydantic validation but does not specify max lengths for all string fields or regex patterns for structured inputs.",
                    risk="Without explicit validation rules, developers may implement inconsistent or insufficient input validation.",
                    recommendation="Define explicit max lengths, allowed character sets, and regex patterns for all API inputs in the design document.",
                    security_acceptance_criteria=["All API inputs have defined max length", "Structured fields have regex validation"],
                    test_recommendations=["Test boundary values for all inputs", "Test injection payloads are rejected"],
                ),
                Finding(
                    id="SEC-002",
                    title="Secrets rotation strategy not defined",
                    category="secrets_management",
                    severity="low",
                    affected_area="Deployment configuration",
                    evidence="The design specifies environment variables for secrets but does not address rotation procedures.",
                    risk="Without rotation procedures, compromised secrets may remain valid indefinitely.",
                    recommendation="Document a secrets rotation procedure and consider adding rotation timestamps to configuration.",
                    security_acceptance_criteria=["Secrets rotation procedure documented"],
                    test_recommendations=["Verify application handles secret rotation gracefully"],
                ),
            ],
            checklist=SecurityChecklist(
                authentication=ChecklistItem(status="pass", notes=["JWT with configurable expiry"]),
                authorization=ChecklistItem(status="pass", notes=["Ownership checks on all resources"]),
                input_validation=ChecklistItem(status="gap", notes=["Validation exists but specifics not fully documented"]),
                data_protection=ChecklistItem(status="pass", notes=["Sensitive fields identified"]),
                audit_logging=ChecklistItem(status="pass", notes=["Audit logging on state changes"]),
                privacy=ChecklistItem(status="pass", notes=["PII minimization mentioned"]),
                secrets_management=ChecklistItem(status="gap", notes=["Env vars used but no rotation plan"]),
                api_security=ChecklistItem(status="pass", notes=["Auth required on all endpoints"]),
                deployment_security=ChecklistItem(status="pass", notes=["Health checks and rollback plan defined"]),
                testing=ChecklistItem(status="pass", notes=["Security tests included in strategy"]),
            ),
            required_before_development=[
                RequiredAction(
                    title="Define explicit input validation rules",
                    reason="Developers need clear specifications to implement consistent validation",
                    maps_to_finding_id="SEC-001",
                ),
            ],
            recommended_before_deployment=[
                RequiredAction(
                    title="Document secrets rotation procedure",
                    reason="Operational security requires rotation capability",
                    maps_to_finding_id="SEC-002",
                ),
            ],
            security_test_plan=SecurityTestPlan(
                unit_tests=["Test input validation boundary values", "Test auth token validation"],
                integration_tests=["Test cross-user access returns 404", "Test ownership enforcement"],
                authorization_tests=["Test all endpoints require auth", "Test project-scoped access"],
                negative_tests=["Test SQL injection payloads rejected", "Test XSS payloads escaped"],
                audit_tests=["Test audit log created for state changes", "Test audit log contains no secrets"],
                manual_tests=["Verify Swagger docs disabled in production", "Review CORS configuration"],
            ),
            open_questions=["What is the secrets rotation frequency requirement?"],
            human_review_notes=["Overall design is security-conscious. Address input validation gaps before development."],
        )
        return json.dumps(output.model_dump(), indent=2)


class OpenAICompatibleSecurityReviewLLMProvider:
    """Provider for Security Review Agent using OpenAI-compatible APIs."""

    def __init__(self, base_url: str, api_key: str, model: str, timeout: int = 60):
        self._base_url = base_url
        self._api_key = api_key
        self._model = model
        self._timeout = timeout

    async def generate_security_review(self, system_prompt: str, user_prompt: str) -> str:
        """Call an OpenAI-compatible chat completions endpoint."""
        import httpx

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._api_key}",
        }
        payload = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.3,
        }

        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.post(
                    f"{self._base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
                return data["choices"][0]["message"]["content"]
        except httpx.TimeoutException:
            raise RuntimeError("LLM request timed out")
        except httpx.HTTPStatusError as e:
            raise RuntimeError(f"LLM request failed with status {e.response.status_code}")
        except (KeyError, IndexError):
            raise RuntimeError("Unexpected LLM response format")
        except Exception:
            raise RuntimeError("LLM request failed")


# ---------------------------------------------------------------------------
# Development Agent providers
# ---------------------------------------------------------------------------

class MockDevelopmentLLMProvider:
    """Mock provider for development agent tests and local development."""

    async def generate_development_plan(self, system_prompt: str, user_prompt: str) -> str:
        """Return a valid deterministic development plan output as JSON."""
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

        output = DevelopmentAgentOutput(
            summary="Implementation plan for the approved design. All prerequisites verified.",
            readiness_summary=ReadinessSummary(
                status="conditional_ready",
                rationale="Planning, design, and security review are all approved. Security gate is conditional_pass — medium findings acknowledged.",
                required_inputs_verified=[
                    "approved_planning_draft",
                    "approved_design_artifact",
                    "approved_security_review",
                ],
                warnings=["Address input validation gaps identified in security review before deployment"],
                blockers=[],
            ),
            implementation_scope=ImplementationScope(
                in_scope=["Backend API endpoints", "Frontend pages", "Database models", "Auth integration", "Tests"],
                out_of_scope=["CI/CD pipeline", "Production deployment", "Performance optimization"],
                assumptions=["SQLite for development", "Mock LLM provider for testing"],
                constraints=["No code generation", "Human approval required"],
            ),
            work_breakdown=[
                WorkBreakdownItem(
                    id="DEV-001",
                    title="Create database models",
                    type="database",
                    description="Add SQLAlchemy model for the new feature with proper indexes and relationships.",
                    depends_on=[],
                    estimated_complexity="medium",
                    acceptance_criteria=["Model created with all fields", "Indexes on foreign keys"],
                    security_notes=["Owner ID must be server-set"],
                    test_notes=["Unit test model creation"],
                ),
                WorkBreakdownItem(
                    id="DEV-002",
                    title="Implement backend API",
                    type="backend",
                    description="Create FastAPI router with CRUD endpoints and ownership checks.",
                    depends_on=["DEV-001"],
                    estimated_complexity="high",
                    acceptance_criteria=["All endpoints return correct status codes", "Ownership enforced"],
                    security_notes=["Validate all inputs with Pydantic", "Return 404 for cross-user access"],
                    test_notes=["API tests for happy path and error cases"],
                ),
                WorkBreakdownItem(
                    id="DEV-003",
                    title="Implement frontend page",
                    type="frontend",
                    description="Create React page with form, list, and detail views.",
                    depends_on=["DEV-002"],
                    estimated_complexity="medium",
                    acceptance_criteria=["All form controls have visible labels", "Loading states shown"],
                    security_notes=["Send Bearer token", "Handle 401 redirect"],
                    test_notes=["Frontend build passes without errors"],
                ),
            ],
            file_change_plan=[
                FileChangePlanItem(
                    path="backend/app/models.py",
                    change_type="modify",
                    purpose="Add new data model",
                    risk_level="medium",
                    notes=["Add to existing models file"],
                ),
                FileChangePlanItem(
                    path="backend/app/feature/router.py",
                    change_type="create",
                    purpose="New API router",
                    risk_level="low",
                    notes=["Follow existing router pattern"],
                ),
                FileChangePlanItem(
                    path="frontend/src/pages/FeaturePage.tsx",
                    change_type="create",
                    purpose="New frontend page",
                    risk_level="low",
                    notes=["Follow existing page pattern"],
                ),
            ],
            backend_plan=BackendPlan(
                models=["FeatureArtifact model with UUID PK, project_id FK, owner_id FK"],
                schemas=["CreateFeatureRequest", "FeatureResponse", "FeatureListItem"],
                services=["generate_feature()", "list_features()", "approve_feature()", "reject_feature()"],
                routers=["POST /generate", "GET /list", "GET /{id}", "POST /approve", "POST /reject"],
                dependencies=["SQLAlchemy", "Pydantic", "FastAPI"],
                error_handling=["Return 404 for not found", "Return 400 for invalid state", "Return 422 for validation errors"],
            ),
            frontend_plan=FrontendPlan(
                pages=["FeaturePage.tsx"],
                components=["FeatureForm", "FeatureList", "FeatureDetail"],
                api_clients=["feature.ts with typed API functions"],
                routing=["Add /projects/:projectId/feature route to App.tsx"],
                state_management=["useState hooks for form and list state"],
                accessibility_notes=["All inputs have visible labels", "Buttons have descriptive text"],
            ),
            api_plan=[
                ApiEndpointPlan(
                    method="POST",
                    path="/api/feature/generate",
                    purpose="Generate new feature artifact",
                    auth_required=True,
                    authorization_rule="User must own the parent project",
                    request_notes=["title field required"],
                    response_notes=["Returns full artifact with output"],
                    error_cases=["401 unauthorized", "404 not found", "400 invalid state"],
                ),
            ],
            database_plan=DatabasePlan(
                new_tables=["feature_artifacts"],
                changed_tables=[],
                relationships=["feature_artifacts.project_id -> projects.id"],
                indexes=["project_id", "owner_id", "status"],
                migration_notes=["Auto-created by SQLAlchemy create_all in dev"],
                rollback_notes=["Drop feature_artifacts table"],
            ),
            security_implementation_plan=SecurityImplementationPlan(
                authentication=["JWT Bearer token required on all endpoints"],
                authorization=["Project ownership check via JOIN query"],
                input_validation=["Pydantic schema with min_length and max_length"],
                data_protection=["No sensitive data in output artifacts"],
                audit_logging=["Log generation, approval, and rejection"],
                secrets_management=["API keys from environment variables only"],
                privacy=["Return 404 to prevent enumeration"],
                security_review_findings_to_address=["SEC-001: Add explicit input validation rules"],
            ),
            test_plan=QAPlan(
                unit_tests=["Test schema validation", "Test parser"],
                api_tests=["Test CRUD endpoints", "Test error cases"],
                integration_tests=["Test full generation flow"],
                authorization_tests=["Test cross-user access blocked"],
                negative_tests=["Test invalid input rejected"],
                audit_tests=["Test audit logs created"],
                frontend_build_checks=["npm run build passes"],
                manual_smoke_tests=["End-to-end manual test"],
            ),
            implementation_sequence=[
                ImplementationStep(
                    step=1,
                    title="Create database model",
                    description="Add model to models.py",
                    commands_to_run=["python -m pytest tests/ -v"],
                    validation=["All existing tests still pass"],
                    rollback_notes=["Remove model from models.py"],
                ),
                ImplementationStep(
                    step=2,
                    title="Implement backend service and router",
                    description="Create service layer and API endpoints",
                    commands_to_run=["python -m pytest tests/ -v"],
                    validation=["New tests pass", "Existing tests pass"],
                    rollback_notes=["Remove router and service files"],
                ),
                ImplementationStep(
                    step=3,
                    title="Implement frontend",
                    description="Create React page and API client",
                    commands_to_run=["npm run build"],
                    validation=["Build passes", "No TypeScript errors"],
                    rollback_notes=["Remove page and API client files"],
                ),
            ],
            review_checklist=[
                "All endpoints require authentication",
                "Ownership checks enforce project scoping",
                "Input validation covers all fields",
                "Audit logs created for state changes",
                "No secrets in responses or logs",
                "Frontend handles 401 and 404",
            ],
            definition_of_done=[
                "All backend tests pass",
                "Frontend build passes",
                "Audit logs verified",
                "No API key exposure",
                "Documentation updated",
            ],
            open_questions=["Should generation be rate-limited per user?"],
            human_review_notes=["Review input validation coverage before deployment"],
        )
        return json.dumps(output.model_dump(), indent=2)


class OpenAICompatibleDevelopmentLLMProvider:
    """Provider for Development Agent using OpenAI-compatible APIs."""

    def __init__(self, base_url: str, api_key: str, model: str, timeout: int = 60):
        self._base_url = base_url
        self._api_key = api_key
        self._model = model
        self._timeout = timeout

    async def generate_development_plan(self, system_prompt: str, user_prompt: str) -> str:
        """Call an OpenAI-compatible chat completions endpoint."""
        import httpx

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._api_key}",
        }
        payload = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.3,
        }

        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.post(
                    f"{self._base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
                return data["choices"][0]["message"]["content"]
        except httpx.TimeoutException:
            raise RuntimeError("LLM request timed out")
        except httpx.HTTPStatusError as e:
            raise RuntimeError(f"LLM request failed with status {e.response.status_code}")
        except (KeyError, IndexError):
            raise RuntimeError("Unexpected LLM response format")
        except Exception:
            raise RuntimeError("LLM request failed")


# ---------------------------------------------------------------------------
# Code Review Agent providers
# ---------------------------------------------------------------------------


class MockCodeReviewLLMProvider:
    """Mock provider for code review agent tests and local development."""

    async def generate_code_review(self, system_prompt: str, user_prompt: str) -> str:
        """Return a valid deterministic code review output as JSON."""
        from app.agents.code_review_schemas import (
            AcceptanceCriterionAlignment,
            CodeReviewAgentOutput,
            DevelopmentPlanAlignment,
            Finding,
            OverallAssessment,
            RecommendedFollowup,
            RequiredBeforeMerge,
            ReviewChecklist,
            ReviewScope,
            SecurityReviewAlignment,
            QATestAssessment,
        )

        output = CodeReviewAgentOutput(
            summary="Code review completed. Implementation follows the approved plan with minor observations.",
            review_scope=ReviewScope(
                diff_files_reviewed=["backend/app/auth/router.py", "backend/tests/test_auth.py"],
                artifacts_reviewed=["planning_draft", "design_artifact", "security_review", "development_plan"],
                lines_changed_summary="2 files changed, 25 additions, 4 deletions",
                limitations=["Mock review — not a real LLM analysis"],
            ),
            overall_assessment=OverallAssessment(
                risk_level="low",
                rationale="Changes are well-scoped and follow the approved development plan.",
            ),
            findings=[
                Finding(
                    id="CR-001",
                    severity="minor",
                    category="maintainability",
                    title="Consider adding docstring to new function",
                    file_path="backend/app/auth/router.py",
                    line_anchor=10,
                    changed_line_anchor=True,
                    evidence="New function added without docstring.",
                    impact="Reduced code readability for future developers.",
                    recommendation="Add a brief docstring explaining the function purpose.",
                    test_recommendations=["Verify docstring presence in code style checks"],
                ),
                Finding(
                    id="CR-002",
                    severity="observation",
                    category="tests",
                    title="Test coverage could include edge case",
                    file_path="backend/tests/test_auth.py",
                    line_anchor=15,
                    changed_line_anchor=True,
                    evidence="Test covers happy path but not empty input.",
                    impact="Minor gap in edge case coverage.",
                    recommendation="Add test for empty input handling.",
                ),
            ],
            acceptance_criteria_alignment=[
                AcceptanceCriterionAlignment(
                    criterion="User can authenticate with valid credentials",
                    status="met",
                    evidence="Auth endpoint implementation matches plan.",
                ),
            ],
            development_plan_alignment=DevelopmentPlanAlignment(
                status="aligned",
                matched_items=["DEV-001: Auth endpoint", "DEV-002: Auth tests"],
                missing_items=[],
                extra_scope_detected=[],
            ),
            security_review_alignment=SecurityReviewAlignment(
                status="aligned",
                addressed_security_items=["Input validation on login", "Password hashing"],
                missing_security_items=[],
                new_security_concerns=[],
            ),
            test_assessment=QATestAssessment(
                status="partial",
                tests_observed_in_diff=["test_login_success", "test_login_invalid_credentials"],
                missing_tests=["test_login_empty_input"],
                recommended_tests=["test_login_rate_limiting"],
            ),
            review_checklist=ReviewChecklist(
                correctness="pass",
                security="pass",
                tests="pass",
                maintainability="pass",
                scope_control="pass",
            ),
            required_before_merge=[],
            recommended_followups=[
                RecommendedFollowup(
                    title="Add edge case tests",
                    reason="Improve test coverage for empty input scenarios.",
                    priority="low",
                ),
            ],
            human_review_notes=["Mock review — human verification recommended for production."],
        )

        return output.model_dump_json()


class OpenAICompatibleCodeReviewLLMProvider:
    """Provider for Code Review Agent using OpenAI-compatible APIs."""

    def __init__(self, base_url: str, api_key: str, model: str, timeout: int = 60):
        self._base_url = base_url
        self._api_key = api_key
        self._model = model
        self._timeout = timeout

    async def generate_code_review(self, system_prompt: str, user_prompt: str) -> str:
        """Call an OpenAI-compatible chat completions endpoint."""
        import httpx

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._api_key}",
        }
        payload = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.3,
        }

        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.post(
                    f"{self._base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
                return data["choices"][0]["message"]["content"]
        except httpx.TimeoutException:
            raise RuntimeError("LLM request timed out")
        except httpx.HTTPStatusError as e:
            raise RuntimeError(f"LLM request failed with status {e.response.status_code}")
        except (KeyError, IndexError):
            raise RuntimeError("Unexpected LLM response format")
        except Exception:
            raise RuntimeError("LLM request failed")


# ---------------------------------------------------------------------------
# Test Agent providers
# ---------------------------------------------------------------------------


class MockTestLLMProvider:
    """Mock provider for test agent tests and local development."""

    async def generate_test_plan(self, system_prompt: str, user_prompt: str) -> str:
        """Return a valid deterministic test plan output as JSON."""
        from app.agents.test_agent_schemas import (
            AuthorizationTestPlan,
            AuditTestPlan,
            CoverageFocus,
            FrontendTestPlan,
            ManualSmokeTest,
            NegativeTestPlan,
            RecommendedCommand,
            RequiredBeforeValidation,
            SuggestedTestFile,
            TestAgentOutput,
            TestCase,
            TestReadinessSummary,
            TestScope,
            TestSuite,
            TraceabilityEntry,
        )

        output = TestAgentOutput(
            summary="Test plan generated. Implementation covers backend API, auth, and audit tests.",
            test_readiness_summary=TestReadinessSummary(
                status="ready_for_test_authoring",
                rationale="All upstream artifacts are approved, code review passed, diff is valid.",
                required_inputs_verified=[
                    "planning_draft_approved",
                    "design_artifact_approved",
                    "security_review_approved",
                    "development_plan_approved",
                    "code_review_approved_and_passed",
                ],
                warnings=["Mock test plan — not a real LLM analysis"],
                blockers=[],
            ),
            scope=TestScope(
                in_scope=["Backend API endpoints", "Auth flows", "Audit logging"],
                out_of_scope=["Performance testing", "Load testing"],
                assumptions=["Database is accessible", "Mock LLM provider used"],
                limitations=["Mock plan — human verification recommended"],
            ),
            coverage_focus=CoverageFocus(
                changed_files=["backend/app/auth/router.py", "backend/tests/test_auth.py"],
                backend_focus=["Authentication endpoint validation"],
                frontend_focus=[],
                api_focus=["POST /api/auth/login", "POST /api/auth/signup"],
                database_focus=["User table operations"],
                security_focus=["Password hashing", "JWT token generation"],
                audit_focus=["Login audit events"],
                accessibility_focus=[],
                not_covered_by_this_plan=["UI visual regression"],
            ),
            test_suites=[
                TestSuite(
                    id="TS-001",
                    name="Auth API Tests",
                    type="api",
                    priority="critical",
                    target_area="backend/app/auth/router.py",
                    description="API-level tests for authentication endpoints.",
                    preconditions=["Test database available", "Mock LLM configured"],
                    test_cases=[
                        TestCase(
                            id="TC-001",
                            title="Login with valid credentials returns token",
                            scenario="User logs in with correct email and password",
                            given=["User exists with email user@test.com"],
                            when=["POST /api/auth/login with valid credentials"],
                            then=["Response status 200", "Body contains access_token"],
                            assertions=["status_code == 200", "access_token is non-empty string"],
                            test_data=["email: user@test.com", "password: testpass123"],
                            mocks_or_fixtures=["create_user_and_token fixture"],
                            maps_to_acceptance_criteria=["User can authenticate"],
                            maps_to_security_requirement=["AUTH-001"],
                            maps_to_code_review_finding=[],
                        ),
                        TestCase(
                            id="TC-002",
                            title="Login with invalid credentials returns 401",
                            scenario="User attempts login with wrong password",
                            given=["User exists with email user@test.com"],
                            when=["POST /api/auth/login with wrong password"],
                            then=["Response status 401"],
                            assertions=["status_code == 401"],
                            test_data=["email: user@test.com", "password: wrongpass"],
                            mocks_or_fixtures=["create_user_and_token fixture"],
                            maps_to_acceptance_criteria=["Invalid credentials rejected"],
                            maps_to_security_requirement=["AUTH-002"],
                            maps_to_code_review_finding=[],
                        ),
                    ],
                ),
                TestSuite(
                    id="TS-002",
                    name="Authorization Tests",
                    type="authorization",
                    priority="high",
                    target_area="backend/app/auth",
                    description="Cross-user isolation and token validation tests.",
                    preconditions=["Two test users created"],
                    test_cases=[
                        TestCase(
                            id="TC-003",
                            title="Missing token returns 401",
                            scenario="Request without Authorization header",
                            given=["No auth token provided"],
                            when=["GET /api/projects without token"],
                            then=["Response status 401"],
                            assertions=["status_code == 401"],
                            test_data=[],
                            mocks_or_fixtures=[],
                            maps_to_acceptance_criteria=[],
                            maps_to_security_requirement=["AUTH-003"],
                            maps_to_code_review_finding=[],
                        ),
                    ],
                ),
            ],
            authorization_test_plan=AuthorizationTestPlan(
                ownership_tests=["Verify user can only access own projects"],
                missing_token_tests=["All protected endpoints return 401 without token"],
                invalid_token_tests=["Expired token returns 401", "Malformed token returns 401"],
                cross_user_access_tests=["User A cannot access User B projects"],
                role_boundary_tests=[],
            ),
            negative_test_plan=NegativeTestPlan(
                invalid_input_tests=["Empty email returns 422", "Invalid email format returns 422"],
                missing_required_field_tests=["Missing password returns 422"],
                invalid_enum_tests=[],
                oversized_payload_tests=["Title > 300 chars returns 422"],
                invalid_state_transition_tests=["Cannot approve already approved artifact"],
            ),
            audit_test_plan=AuditTestPlan(
                actions_that_must_emit_audit_logs=["login", "signup", "project_created"],
                metadata_safety_checks=["Audit metadata does not contain passwords or tokens"],
                cross_user_audit_visibility_tests=["User cannot read other user audit logs"],
            ),
            frontend_test_plan=FrontendTestPlan(
                build_checks=["npm run build succeeds without errors"],
                component_tests=[],
                form_validation_tests=["Login form validates required fields"],
                routing_tests=["Protected routes redirect to login"],
                accessibility_checks=["Form labels associated with inputs"],
                manual_ui_checks=["Login flow works end-to-end in browser"],
            ),
            suggested_test_files=[
                SuggestedTestFile(
                    path="backend/tests/test_auth.py",
                    change_type="modify",
                    purpose="Add edge case tests for auth endpoints",
                    related_source_files=["backend/app/auth/router.py"],
                    risk_level="medium",
                ),
            ],
            recommended_commands=[
                RecommendedCommand(
                    command="pytest backend/tests/test_auth.py -v",
                    purpose="Run focused auth tests",
                    scope="focused",
                    when_to_run="After implementing auth test changes",
                ),
                RecommendedCommand(
                    command="pytest backend/tests/ -v",
                    purpose="Run full backend test suite",
                    scope="full",
                    when_to_run="Before submitting PR",
                ),
            ],
            traceability_matrix=[
                TraceabilityEntry(
                    source="acceptance_criterion",
                    source_ref="User can authenticate with valid credentials",
                    test_case_ids=["TC-001"],
                    coverage_status="planned",
                ),
                TraceabilityEntry(
                    source="security_requirement",
                    source_ref="AUTH-001: Secure authentication",
                    test_case_ids=["TC-001", "TC-002"],
                    coverage_status="planned",
                ),
            ],
            required_before_validation=[
                RequiredBeforeValidation(
                    title="Implement TC-001 and TC-002",
                    reason="Core auth tests must pass before validation.",
                    maps_to_test_case_id="TC-001",
                ),
            ],
            manual_smoke_tests=[
                ManualSmokeTest(
                    id="SM-001",
                    title="End-to-end login flow",
                    steps=[
                        "Navigate to /login",
                        "Enter valid credentials",
                        "Click Login button",
                        "Verify redirect to dashboard",
                    ],
                    expected_result="User sees project dashboard after successful login.",
                ),
            ],
            human_review_notes=["Mock test plan — human verification recommended for production."],
            open_questions=[],
        )

        return output.model_dump_json()


class OpenAICompatibleTestLLMProvider:
    """Provider for Test Agent using OpenAI-compatible APIs."""

    def __init__(self, base_url: str, api_key: str, model: str, timeout: int = 60):
        self._base_url = base_url
        self._api_key = api_key
        self._model = model
        self._timeout = timeout

    async def generate_test_plan(self, system_prompt: str, user_prompt: str) -> str:
        """Call an OpenAI-compatible chat completions endpoint."""
        import httpx

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._api_key}",
        }
        payload = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.3,
        }

        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.post(
                    f"{self._base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
                return data["choices"][0]["message"]["content"]
        except httpx.TimeoutException:
            raise RuntimeError("LLM request timed out")
        except httpx.HTTPStatusError as e:
            raise RuntimeError(f"LLM request failed with status {e.response.status_code}")
        except (KeyError, IndexError):
            raise RuntimeError("Unexpected LLM response format")
        except Exception:
            raise RuntimeError("LLM request failed")


# ---------------------------------------------------------------------------
# Security Test Agent providers
# ---------------------------------------------------------------------------


class MockSecurityTestLLMProvider:
    """Mock provider for security test agent tests and local development."""

    async def generate_security_test_plan(self, system_prompt: str, user_prompt: str) -> str:
        """Return a valid deterministic security test plan output as JSON."""
        from app.agents.security_test_schemas import (
            AbuseCase,
            ApiSecurityTestPlan,
            AuditLoggingTestPlan,
            AuthenticationTestPlan,
            AuthorizationTestPlan,
            DataProtectionTestPlan,
            DependencyCommand,
            DependencySecurityTestPlan,
            DeploymentSecurityChecks,
            InputValidationTestPlan,
            ManualSecurityValidation,
            PrivacyTestPlan,
            RecommendedSecurityCommand,
            RequiredBeforeSecurityValidation,
            SecretsAndConfigTestPlan,
            SecurityFocus,
            SecurityTestAgentOutput,
            SecurityTestCase,
            SecurityTestReadinessSummary,
            SecurityTestScope,
            SecurityTestSuite,
            SecurityTraceabilityEntry,
            SuggestedSecurityTestFile,
        )

        output = SecurityTestAgentOutput(
            summary="Security test plan generated. Covers authentication, authorization, input validation, and audit logging security tests.",
            security_test_readiness_summary=SecurityTestReadinessSummary(
                status="ready_for_security_test_authoring",
                rationale="All upstream artifacts approved, code review passed, test plan approved, diff hashes match.",
                required_inputs_verified=[
                    "approved_planning_draft",
                    "approved_design_artifact",
                    "approved_security_review",
                    "approved_development_plan",
                    "approved_passing_code_review",
                    "approved_test_plan",
                    "matching_diff",
                ],
                warnings=["Mock security test plan — not a real LLM analysis"],
                blockers=[],
            ),
            scope=SecurityTestScope(
                in_scope=["Authentication endpoint security", "Authorization ownership checks", "Input validation", "Audit logging"],
                out_of_scope=["Performance testing", "Infrastructure security"],
                assumptions=["Database is accessible", "Mock LLM provider used"],
                limitations=["Mock plan — human verification recommended"],
            ),
            security_focus=SecurityFocus(
                changed_files=["backend/app/auth/router.py"],
                authentication_focus=["JWT token validation", "Login endpoint security"],
                authorization_focus=["Project ownership enforcement"],
                input_validation_focus=["Login request validation"],
                data_protection_focus=["Password not returned in responses"],
                audit_logging_focus=["Login events audit"],
                secrets_and_config_focus=["JWT secret from env"],
                dependency_security_focus=[],
                api_security_focus=["Auth endpoint error responses"],
                privacy_focus=["User email handling"],
                deployment_security_focus=[],
                not_covered_by_this_plan=["Network security"],
            ),
            gap_findings=[],
            security_test_suites=[
                SecurityTestSuite(
                    id="SEC-TEST-001",
                    name="Authentication Security Tests",
                    type="authentication",
                    priority="critical",
                    target_area="backend/app/auth/router.py",
                    description="Security tests for authentication endpoints.",
                    preconditions=["Test database available"],
                    test_cases=[
                        SecurityTestCase(
                            id="SEC-TC-001",
                            title="Missing token returns 401",
                            scenario="Request without Authorization header to protected endpoint",
                            given=["No auth token provided"],
                            when=["GET /api/projects without token"],
                            then=["Response status 401 or 403"],
                            assertions=["status_code in (401, 403)"],
                        ),
                        SecurityTestCase(
                            id="SEC-TC-002",
                            title="Invalid token returns 401",
                            scenario="Request with malformed JWT token",
                            given=["Invalid JWT token"],
                            when=["GET /api/projects with invalid token"],
                            then=["Response status 401"],
                            assertions=["status_code == 401"],
                            test_data=["token: invalid-jwt-token"],
                            maps_to_security_requirement=["AUTH-002"],
                        ),
                    ],
                ),
                SecurityTestSuite(
                    id="SEC-TEST-002",
                    name="Authorization Security Tests",
                    type="authorization",
                    priority="high",
                    target_area="backend/app/projects",
                    description="Cross-user isolation and ownership tests.",
                    preconditions=["Two test users created"],
                    test_cases=[
                        SecurityTestCase(
                            id="SEC-TC-003",
                            title="User cannot access another user's project",
                            scenario="Cross-user project access attempt",
                            given=["User A owns project X", "User B is authenticated"],
                            when=["User B tries GET /api/projects/{X}"],
                            then=["Response status 404"],
                            assertions=["status_code == 404"],
                            maps_to_security_requirement=["AUTHZ-001"],
                            maps_to_security_review_finding=["SEC-001"],
                        ),
                    ],
                ),
            ],
            authentication_test_plan=AuthenticationTestPlan(
                missing_token_tests=["All protected endpoints return 401/403 without token"],
                invalid_token_tests=["Malformed JWT returns 401", "Expired token returns 401"],
                expired_token_tests=["Token past expiry time returns 401"],
                inactive_user_tests=[],
                session_boundary_tests=[],
            ),
            authorization_test_plan=AuthorizationTestPlan(
                ownership_tests=["User can only access own projects"],
                cross_user_access_tests=["User A cannot access User B projects"],
                role_boundary_tests=[],
                object_level_authorization_tests=["Object-level ownership check on all resources"],
                state_transition_authorization_tests=["Cannot approve another user's artifacts"],
            ),
            input_validation_test_plan=InputValidationTestPlan(
                invalid_input_tests=["Empty email returns 422"],
                missing_required_field_tests=["Missing password returns 422"],
                invalid_enum_tests=[],
                oversized_payload_tests=["Title > 300 chars returns 422"],
                malformed_json_tests=["Non-JSON body returns 422"],
                injection_like_input_tests=["SQL injection payload in email field"],
            ),
            data_protection_test_plan=DataProtectionTestPlan(
                sensitive_response_field_checks=["Password hash not in response"],
                error_message_safety_checks=["Error messages do not expose internals"],
                data_minimization_checks=["Responses contain only necessary fields"],
                cross_user_data_leakage_checks=["No data from other users in responses"],
            ),
            audit_logging_test_plan=AuditLoggingTestPlan(
                actions_that_must_emit_audit_logs=["login", "project_created", "artifact_approved"],
                metadata_safety_checks=["Audit metadata does not contain passwords or tokens"],
                secret_redaction_checks=["No API keys in audit logs"],
                cross_user_audit_visibility_tests=["User cannot read other user audit logs"],
            ),
            secrets_and_config_test_plan=SecretsAndConfigTestPlan(
                hardcoded_secret_checks=["No hardcoded API keys in source"],
                env_config_checks=["JWT_SECRET_KEY loaded from env"],
                frontend_secret_exposure_checks=["No secrets in frontend bundle"],
                safe_failure_mode_checks=["App starts safely with mock provider"],
            ),
            dependency_security_test_plan=DependencySecurityTestPlan(
                recommended_dependency_commands=[
                    DependencyCommand(
                        command="pip-audit",
                        purpose="Check Python dependencies for known vulnerabilities",
                        scope="backend",
                        when_to_run="Before deployment",
                    ),
                ],
                dependency_review_notes=["Review all transitive dependencies"],
                known_limitations=["pip-audit requires network access"],
            ),
            api_security_test_plan=ApiSecurityTestPlan(
                safe_error_response_tests=["404 does not expose internal paths"],
                method_authorization_tests=["All state-changing endpoints require auth"],
                id_enumeration_tests=["UUIDs prevent sequential ID enumeration"],
                rate_limit_or_abuse_notes=["Rate limiting on auth endpoints"],
            ),
            privacy_test_plan=PrivacyTestPlan(
                user_data_isolation_tests=["Users only see own data"],
                minimum_data_exposure_tests=["List endpoints return minimal fields"],
                retention_or_deletion_notes=["Consider data retention policy"],
            ),
            deployment_security_checks=DeploymentSecurityChecks(
                environment_variable_checks=["All secrets from env vars"],
                cors_checks=["CORS restricted to configured origins"],
                migration_safety_checks=["Migrations do not drop data"],
                rollback_security_checks=["Rollback does not expose data"],
                monitoring_and_alerting_checks=["Health check endpoint available"],
            ),
            abuse_cases=[
                AbuseCase(
                    id="ABUSE-001",
                    title="Cross-user data theft",
                    attacker_goal="Access another user's project data",
                    scenario="Authenticated user manipulates project IDs in API requests",
                    expected_control="Ownership check returns 404 for non-owned resources",
                    recommended_test="Test cross-user access for all resource endpoints",
                    priority="critical",
                ),
            ],
            suggested_security_test_files=[
                SuggestedSecurityTestFile(
                    path="backend/tests/test_auth_security.py",
                    change_type="create",
                    purpose="Dedicated security tests for auth endpoints",
                    related_source_files=["backend/app/auth/router.py"],
                    risk_level="high",
                ),
            ],
            recommended_security_commands=[
                RecommendedSecurityCommand(
                    command="pytest backend/tests/ -k security -v",
                    purpose="Run security-focused tests",
                    scope="focused",
                    when_to_run="After implementing security test cases",
                    notes="Covers cross-user isolation and auth tests",
                ),
            ],
            traceability_matrix=[
                SecurityTraceabilityEntry(
                    source="security_requirement",
                    source_ref="AUTH-001: All endpoints require authentication",
                    security_test_case_ids=["SEC-TC-001", "SEC-TC-002"],
                    coverage_status="planned",
                ),
                SecurityTraceabilityEntry(
                    source="security_review_finding",
                    source_ref="SEC-001: Input validation rules not fully specified",
                    security_test_case_ids=["SEC-TC-003"],
                    coverage_status="planned",
                ),
            ],
            required_before_security_validation=[],
            manual_security_validation=[
                ManualSecurityValidation(
                    id="MAN-SEC-001",
                    title="Manual cross-user isolation check",
                    steps=[
                        "Log in as User A",
                        "Create a project",
                        "Log in as User B",
                        "Attempt to access User A's project via API",
                        "Verify 404 is returned",
                    ],
                    expected_result="User B cannot access User A's project",
                    notes=["Test with browser dev tools or curl"],
                ),
            ],
            human_review_notes=["Mock security test plan — human verification recommended for production."],
            open_questions=[],
        )

        return output.model_dump_json()


class OpenAICompatibleSecurityTestLLMProvider:
    """Provider for Security Test Agent using OpenAI-compatible APIs."""

    def __init__(self, base_url: str, api_key: str, model: str, timeout: int = 60):
        self._base_url = base_url
        self._api_key = api_key
        self._model = model
        self._timeout = timeout

    async def generate_security_test_plan(self, system_prompt: str, user_prompt: str) -> str:
        """Call an OpenAI-compatible chat completions endpoint."""
        import httpx

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._api_key}",
        }
        payload = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.3,
        }

        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.post(
                    f"{self._base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
                return data["choices"][0]["message"]["content"]
        except httpx.TimeoutException:
            raise RuntimeError("LLM request timed out")
        except httpx.HTTPStatusError as e:
            raise RuntimeError(f"LLM request failed with status {e.response.status_code}")
        except (KeyError, IndexError):
            raise RuntimeError("Unexpected LLM response format")
        except Exception:
            raise RuntimeError("LLM request failed")


class MockDeploymentReadinessLLMProvider:
    """Mock provider for deployment readiness agent tests and local development."""

    async def generate_deployment_readiness(self, system_prompt: str, user_prompt: str) -> str:
        """Return a valid deterministic deployment readiness output as JSON."""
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
            RecommendedCommand,
            ReleaseChecklistItem,
            ReleaseScope,
            RequiredBeforeDeployment,
            RollbackPlan,
            SecurityCommand,
            ValidationCommand,
            ValidationPlan,
        )

        output = DeploymentReadinessAgentOutput(
            summary="Deployment readiness assessment complete. System is ready for release preparation to staging environment.",
            deployment_readiness_summary=DeploymentReadinessSummary(
                status="ready_for_release_preparation",
                rationale="All upstream artifacts approved, code review passed, security test plan approved and ready, diff hashes match across chain.",
                required_inputs_verified=[
                    "approved_planning_draft",
                    "approved_design_artifact",
                    "approved_security_review",
                    "approved_development_plan",
                    "approved_passing_code_review",
                    "approved_test_plan",
                    "approved_security_test_plan",
                    "matching_diff_hash",
                ],
                warnings=["Mock deployment readiness plan — not a real LLM analysis"],
                blockers=[],
            ),
            release_scope=ReleaseScope(
                target_environment="staging",
                in_scope=["Backend API changes", "Frontend UI updates", "Database schema changes"],
                out_of_scope=["Infrastructure provisioning", "DNS changes"],
                assumptions=["Staging environment matches production config", "Database migrations are backward-compatible"],
                limitations=["Mock plan — human verification recommended"],
                release_notes=["New deployment readiness feature added"],
            ),
            deployment_focus=DeploymentFocusOutput(
                changed_files=["backend/app/auth/router.py", "frontend/src/App.tsx"],
                backend_focus=["API endpoint changes in auth module"],
                frontend_focus=["UI component updates"],
                database_migration_focus=[],
                configuration_focus=["New environment variables required"],
                secrets_focus=["JWT_SECRET_KEY must be set"],
                cors_networking_focus=["CORS origins configured"],
                health_check_focus=["Health endpoint available at /health"],
                monitoring_focus=["Application logs structured"],
                rollback_focus=["Database backward-compatible"],
                operational_risk_focus=[],
                not_covered_by_this_plan=["Load testing"],
            ),
            readiness_findings=[
                ReadinessFinding(
                    id="DR-001",
                    title="Environment variables must be configured",
                    category="environment_config",
                    severity="medium",
                    evidence="New env vars required: DEPLOYMENT_READINESS_AGENT_PROMPT_VERSION",
                    risk="Application may fail to start without proper configuration",
                    recommendation="Verify all required environment variables are set before deployment",
                    required_before_deployment=False,
                ),
                ReadinessFinding(
                    id="DR-002",
                    title="Database schema auto-created on startup",
                    category="database_migration",
                    severity="low",
                    evidence="Tables are auto-created via Base.metadata.create_all in lifespan",
                    risk="No formal migration tracking",
                    recommendation="Consider adding Alembic for production migrations",
                    required_before_deployment=False,
                ),
            ],
            environment_configuration=EnvironmentConfiguration(
                required_environment_variables=[
                    EnvironmentVariable(
                        name="JWT_SECRET_KEY",
                        purpose="Sign and verify JWT tokens",
                        secret=True,
                        required=True,
                        validation_notes=["Must be at least 32 characters", "Do not use default value"],
                    ),
                    EnvironmentVariable(
                        name="DATABASE_URL",
                        purpose="Database connection string",
                        secret=True,
                        required=True,
                        validation_notes=["Use async driver for production"],
                    ),
                ],
                configuration_checks=["Verify all env vars are set", "Check CORS origins match deployment domain"],
                secret_handling_checks=["Secrets loaded from environment, not hardcoded"],
                frontend_runtime_config_checks=["API base URL configured correctly"],
                backend_runtime_config_checks=["LLM provider settings configured"],
            ),
            database_and_migration_plan=DatabaseAndMigrationPlan(
                migration_required=False,
                migration_checks=["Tables auto-created on startup"],
                data_integrity_checks=["Foreign key constraints enforced"],
                backward_compatibility_checks=["New tables only, no breaking changes"],
                rollback_migration_notes=["Drop new tables if rolling back"],
                manual_dba_review_needed=False,
            ),
            build_and_package_plan=BuildAndPackagePlan(
                backend_build_checks=["pip install -r requirements.txt succeeds", "No import errors"],
                frontend_build_checks=["npm run build succeeds", "No TypeScript errors"],
                container_or_package_notes=["Consider Docker multi-stage build for production"],
                artifact_versioning_notes=["Tag release with semantic version"],
                recommended_commands=[
                    RecommendedCommand(
                        command="pip install -r requirements.txt",
                        purpose="Install backend dependencies",
                        scope="backend",
                        when_to_run="Before deployment",
                        notes="Use --trusted-host flags if needed",
                    ),
                    RecommendedCommand(
                        command="npm run build",
                        purpose="Build frontend production bundle",
                        scope="frontend",
                        when_to_run="Before deployment",
                        notes="Verify no build errors",
                    ),
                ],
            ),
            validation_plan=ValidationPlan(
                required_test_commands=[
                    ValidationCommand(
                        command="pytest backend/tests/ -v",
                        purpose="Run all backend tests",
                        scope="full",
                        when_to_run="Before deployment",
                        notes="All tests must pass",
                    ),
                ],
                required_security_commands=[
                    SecurityCommand(
                        command="pip-audit",
                        purpose="Check for known vulnerabilities in dependencies",
                        scope="backend",
                        when_to_run="Before deployment",
                        notes="Fix any critical or high severity findings",
                    ),
                ],
                manual_validation_steps=["Verify health endpoint responds"],
                acceptance_validation_steps=["Test core user flows end-to-end"],
                security_validation_steps=["Verify auth endpoints reject invalid tokens"],
            ),
            rollback_plan=RollbackPlan(
                rollback_strategy="Revert to previous deployment version and restart services",
                rollback_steps=[
                    "Stop current deployment",
                    "Revert to previous container image or code version",
                    "Restart services",
                    "Verify health check passes",
                    "Monitor logs for errors",
                ],
                data_rollback_notes=["New tables can be dropped safely if no data written"],
                feature_flag_or_toggle_notes=["No feature flags required for this release"],
                rollback_validation_steps=["Health check passes", "Core flows work"],
                rollback_owner_notes=["DevOps team responsible for rollback execution"],
            ),
            monitoring_and_operations=MonitoringAndOperations(
                health_checks=["/health endpoint returns 200"],
                logs_to_monitor=["Application startup logs", "Error logs for 5xx responses"],
                metrics_to_monitor=["Request latency", "Error rate"],
                alerts_to_configure=["Alert on 5xx error rate > 1%", "Alert on health check failure"],
                dashboards_or_views=["Application health dashboard"],
                post_deployment_observation_window="30 minutes active monitoring after deployment",
            ),
            release_checklist=[
                ReleaseChecklistItem(
                    id="RC-001",
                    title="All tests pass",
                    category="pre_deploy",
                    required=True,
                    owner_role="Developer",
                    instructions=["Run pytest and verify 0 failures"],
                    evidence_to_collect=["Test run output showing all pass"],
                ),
                ReleaseChecklistItem(
                    id="RC-002",
                    title="Environment variables configured",
                    category="pre_deploy",
                    required=True,
                    owner_role="DevOps",
                    instructions=["Set all required env vars in target environment"],
                    evidence_to_collect=["Screenshot of env config (secrets redacted)"],
                ),
                ReleaseChecklistItem(
                    id="RC-003",
                    title="Deploy backend service",
                    category="deploy",
                    required=True,
                    owner_role="DevOps",
                    instructions=["Deploy new backend version", "Verify startup logs clean"],
                    evidence_to_collect=["Deployment log"],
                ),
                ReleaseChecklistItem(
                    id="RC-004",
                    title="Verify health check",
                    category="post_deploy",
                    required=True,
                    owner_role="DevOps",
                    instructions=["GET /health returns 200 with status ok"],
                    evidence_to_collect=["Health check response"],
                ),
            ],
            deployment_sequence=[
                DeploymentSequenceStep(
                    step=1,
                    title="Pre-deployment validation",
                    description="Run all tests and security checks before proceeding",
                    manual_or_automated="automated",
                    commands_or_actions=["pytest backend/tests/ -v", "npm run build"],
                    validation=["All tests pass", "Build succeeds"],
                    rollback_if_failed=["Fix issues before proceeding"],
                ),
                DeploymentSequenceStep(
                    step=2,
                    title="Deploy backend",
                    description="Deploy the new backend version to staging",
                    manual_or_automated="automated",
                    commands_or_actions=["Deploy container or restart service"],
                    validation=["Health check passes", "No startup errors in logs"],
                    rollback_if_failed=["Revert to previous version"],
                ),
                DeploymentSequenceStep(
                    step=3,
                    title="Deploy frontend",
                    description="Deploy the new frontend bundle",
                    manual_or_automated="automated",
                    commands_or_actions=["Upload built assets to CDN/server"],
                    validation=["Frontend loads without errors"],
                    rollback_if_failed=["Revert to previous frontend build"],
                ),
                DeploymentSequenceStep(
                    step=4,
                    title="Post-deployment verification",
                    description="Verify system is functioning correctly after deployment",
                    manual_or_automated="manual",
                    commands_or_actions=["Test core user flows", "Check monitoring dashboards"],
                    validation=["No errors in logs", "All core flows work"],
                    rollback_if_failed=["Trigger full rollback"],
                ),
            ],
            approval_requirements=ApprovalRequirements(
                required_approvals=["Tech Lead approval", "Security review sign-off"],
                human_review_required=False,
                approval_notes=["All automated checks pass — human review optional for staging"],
            ),
            traceability_matrix=[
                DeploymentTraceabilityEntry(
                    source="security_test_plan",
                    source_ref="Security test plan approved with ready gate",
                    deployment_check_ids=["RC-001"],
                    coverage_status="planned",
                ),
                DeploymentTraceabilityEntry(
                    source="code_review",
                    source_ref="Code review passed with pass gate",
                    deployment_check_ids=["RC-001", "RC-003"],
                    coverage_status="planned",
                ),
            ],
            required_before_deployment=[
                RequiredBeforeDeployment(
                    title="Configure environment variables",
                    reason="Application requires proper env var configuration to start",
                    maps_to_finding_id="DR-001",
                ),
            ],
            manual_release_manager_notes=["Review deployment sequence before executing in production"],
            human_review_notes=["Mock deployment readiness plan — human verification recommended for production deployments."],
            open_questions=[],
        )

        return output.model_dump_json()


class OpenAICompatibleDeploymentReadinessLLMProvider:
    """Provider for Deployment Readiness Agent using OpenAI-compatible APIs."""

    def __init__(self, base_url: str, api_key: str, model: str, timeout: int = 60):
        self._base_url = base_url
        self._api_key = api_key
        self._model = model
        self._timeout = timeout

    async def generate_deployment_readiness(self, system_prompt: str, user_prompt: str) -> str:
        """Call an OpenAI-compatible chat completions endpoint."""
        import httpx

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._api_key}",
        }
        payload = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.3,
        }

        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.post(
                    f"{self._base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
                return data["choices"][0]["message"]["content"]
        except httpx.TimeoutException:
            raise RuntimeError("LLM request timed out")
        except httpx.HTTPStatusError as e:
            raise RuntimeError(f"LLM request failed with status {e.response.status_code}")
        except (KeyError, IndexError):
            raise RuntimeError("Unexpected LLM response format")
        except Exception:
            raise RuntimeError("LLM request failed")


# ---------------------------------------------------------------------------
# Orchestrator Agent LLM Providers
# ---------------------------------------------------------------------------


class OrchestratorLLMProvider(Protocol):
    """Protocol for Orchestrator Agent LLM providers."""

    async def generate_guidance(self, system_prompt: str, user_prompt: str) -> str:
        """Generate orchestrator guidance. Returns raw text."""
        ...


class MockOrchestratorLLMProvider:
    """Mock provider returning valid Orchestrator guidance JSON for tests."""

    async def generate_guidance(self, system_prompt: str, user_prompt: str) -> str:
        from app.agents.orchestrator_schemas import (
            HumanGuidance,
            OrchestratorGuidanceOutput,
            RiskSummary,
            SecuritySummary,
        )

        output = OrchestratorGuidanceOutput(
            human_guidance=HumanGuidance(
                plain_language_status="The project is progressing through the SDLC lifecycle.",
                why_this_is_next="The deterministic evaluator identified the next required step based on the current artifact chain.",
                what_not_to_skip=[
                    "Do not skip security design review.",
                    "Do not skip code review gate verification.",
                ],
                questions_for_human=[
                    "Are there any external dependencies that could affect the timeline?",
                ],
            ),
            risk_summary=RiskSummary(
                overall_risk="low",
                risk_drivers=["Standard SDLC progression."],
                risk_reduction_next_steps=["Complete the next recommended action."],
            ),
            security_summary=SecuritySummary(
                security_gates_satisfied=[],
                security_gates_pending=["Security design review."],
                security_blockers=[],
                audit_notes=["All actions are audited."],
            ),
            open_questions=["No open questions at this time."],
        )
        return json.dumps(output.model_dump(), indent=2)


class OpenAICompatibleOrchestratorLLMProvider:
    """OpenAI-compatible provider for Orchestrator Agent."""

    def __init__(self, base_url: str, api_key: str, model: str, timeout: int = 60):
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._model = model
        self._timeout = timeout

    async def generate_guidance(self, system_prompt: str, user_prompt: str) -> str:
        import httpx

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._api_key}",
        }
        payload = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.3,
        }
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.post(
                    f"{self._base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
                return data["choices"][0]["message"]["content"]
        except httpx.TimeoutException:
            raise RuntimeError("LLM request timed out")
        except httpx.HTTPStatusError as e:
            raise RuntimeError(f"LLM request failed with status {e.response.status_code}")
        except (KeyError, IndexError):
            raise RuntimeError("Unexpected LLM response format")
        except Exception:
            raise RuntimeError("LLM request failed")
