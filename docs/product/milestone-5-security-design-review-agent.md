# Milestone 5 — Security Design Review Agent

## Summary

Milestone 5 adds the Security Design Review Agent to the SecureFlow pipeline. This agent performs automated security assessments of approved design artifacts, producing structured findings, a security checklist, and a deterministic gate result that controls whether development can proceed.

## Features Delivered

### Backend

1. **Agent Framework** (`backend/app/agents/`)
   - `security_review_schemas.py` — Pydantic models for structured output (findings, checklist, risk assessment, test plan)
   - `security_review_prompts.py` — System/user prompt templates with anti-injection protection
   - `security_review_parser.py` — JSON extraction and validation from raw LLM output
   - `security_review_agent.py` — Agent runner orchestrating prompt → LLM → parse → result

2. **LLM Providers** (`backend/app/agents/llm_provider.py`)
   - `MockSecurityReviewLLMProvider` — Returns deterministic output (2 findings, medium risk)
   - `OpenAICompatibleSecurityReviewLLMProvider` — Calls configurable OpenAI-compatible endpoint

3. **Security Reviews Module** (`backend/app/security_reviews/`)
   - `gate.py` — Deterministic gate evaluation (pass/conditional_pass/fail/needs_human_review)
   - `schemas.py` — Request/response Pydantic schemas
   - `service.py` — Business logic (generate, list, get, approve, reject)
   - `router.py` — FastAPI router with 5 endpoints

4. **Data Model** (`backend/app/models.py`)
   - `SecurityReviewArtifact` — Full model with gate_result, overall_risk, output_json, timestamps

5. **API Endpoints**
   - `POST /api/design-artifacts/{id}/security-reviews/generate` — Generate review
   - `GET /api/projects/{id}/security-reviews` — List reviews
   - `GET /api/security-reviews/{id}` — Get review detail
   - `POST /api/security-reviews/{id}/approve` — Approve review
   - `POST /api/security-reviews/{id}/reject` — Reject review

### Frontend

1. **API Client** (`frontend/src/api/securityReviews.ts`)
   - Type-safe functions for all 5 endpoints

2. **Security Reviews Page** (`frontend/src/pages/SecurityReviewsPage.tsx`)
   - Select approved design artifact
   - Enter title and generate review
   - View gate result badge (color-coded)
   - View overall risk badge
   - View findings grouped by severity
   - View security checklist table
   - View required-before-development items
   - View security test plan
   - Approve/reject buttons (approve disabled for fail gate)

3. **Navigation**
   - Route: `/projects/:projectId/security-reviews`
   - Link from Project Detail page

### Testing (56 new tests, 206 total)

- Schema validation (12 tests)
- Parser (9 tests)
- Gate logic (10 tests)
- API integration (17 tests)
- Security/ownership isolation (8 tests)

## Architecture Decisions

1. **Gate computed server-side** — Never trust LLM's self-assessment
2. **Strict schema validation** — Invalid output → failed status, not silently accepted
3. **Ownership isolation** — 404 (not 403) prevents resource enumeration
4. **Prompt versioning** — Every artifact records which prompt version generated it
5. **Audit logging** — All state transitions (generate, approve, reject) logged

## Configuration

```env
LLM_PROVIDER=mock          # or "openai"
LLM_API_KEY=change-me      # required for openai
LLM_MODEL=llama3.2:1b      # model name
LLM_BASE_URL=              # optional, for local models
SECURITY_REVIEW_AGENT_PROMPT_VERSION=v1
```

## What's NOT Included (Future Work)

- Development Agent (Milestone 6+)
- Auto-remediation / code generation
- Multi-reviewer workflows
- Integration with external vulnerability scanners
- Real-time LLM streaming
