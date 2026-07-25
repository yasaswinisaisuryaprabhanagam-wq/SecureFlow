# Development Agent MVP

## Overview

The Development Agent takes approved planning, design, and security review artifacts and generates a structured **Development Plan Artifact**. This MVP does **not** write or modify source code — it creates a plan only.

## Architecture

```
Security Review (approved, gate pass/conditional_pass)
        │
        ▼
┌─────────────────────────┐
│  Readiness Evaluation   │  ← Deterministic (not LLM)
│  evaluate_development_  │
│  readiness()            │
└─────────────────────────┘
        │
        ▼
┌─────────────────────────┐
│  Development Agent      │  ← LLM-powered
│  run_development_agent()│
└─────────────────────────┘
        │
        ▼
┌─────────────────────────┐
│  DevelopmentPlanArtifact │  ← Stored in DB
└─────────────────────────┘
```

## Components

### Readiness Evaluation (`development/readiness.py`)
Deterministic check of prerequisite artifacts:
- Planning draft must be approved
- Design artifact must be approved
- Security review must be approved with gate pass or conditional_pass
- If all pass → `ready` or `conditional_ready`
- If any fail → `blocked`

### Development Agent (`agents/development_agent.py`)
Orchestrates LLM interaction:
1. Gathers all input artifacts
2. Builds system + user prompts
3. Calls LLM provider
4. Parses structured JSON output
5. Returns `DevelopmentAgentResult`

### Development Schemas (`agents/development_schemas.py`)
Pydantic models for the structured output:
- `ReadinessSummary` — LLM's assessment (not trusted for gating)
- `ImplementationScope` — what's in/out of scope
- `WorkBreakdownItem` — individual tasks
- `FileChangePlanItem` — files to create/modify
- `BackendPlan`, `FrontendPlan`, `ApiEndpointPlan`, `DatabasePlan`
- `SecurityImplementationPlan`, `QAPlan`
- `ImplementationStep` — ordered sequence
- `DevelopmentAgentOutput` — top-level container

### Service Layer (`development/service.py`)
Business logic:
- `generate_development_plan()` — full generation flow
- `list_development_plans()` — filtered by project + owner
- `get_plan_for_user()` — ownership check
- `approve_plan()` / `reject_plan()` — status transitions

### API Endpoints (`development/router.py`)
| Method | Path | Purpose |
|--------|------|---------|
| POST | `/api/security-reviews/{id}/development-plans/generate` | Generate plan |
| GET | `/api/projects/{id}/development-plans` | List plans |
| GET | `/api/development-plans/{id}` | Get plan detail |
| POST | `/api/development-plans/{id}/approve` | Approve plan |
| POST | `/api/development-plans/{id}/reject` | Reject plan |

## Constraints

- No source code generation or modification
- No auto-fix capabilities
- Readiness is computed deterministically, not from LLM
- Approval/rejection only from `generated` status
- Owner-scoped: only the creating user can view/approve/reject
- Mock provider returns 3 work items with `conditional_ready` readiness
