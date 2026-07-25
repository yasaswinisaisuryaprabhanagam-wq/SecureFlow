# Milestone 3 — Planning Agent MVP

## Overview

Milestone 3 introduces the first AI agent in SecureFlow: the Planning Agent. It converts raw product ideas into structured, security-aware project plans saved as draft artifacts.

## Features

1. **Planning Draft Generation** — Submit an idea, receive a structured plan
2. **Draft Lifecycle** — Generated → Approved or Rejected
3. **Structured Output** — Validated JSON with goals, epics, stories, security considerations
4. **Audit Trail** — All generation, approval, and rejection events are logged
5. **Security** — Project-scoped, owner-only access, no API key exposure

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | /api/projects/{id}/planning-drafts/generate | Generate a planning draft |
| GET | /api/projects/{id}/planning-drafts | List project's planning drafts |
| GET | /api/planning-drafts/{id} | Get a planning draft |
| POST | /api/planning-drafts/{id}/approve | Approve a generated draft |
| POST | /api/planning-drafts/{id}/reject | Reject a generated draft |

## Frontend

- Route: `/projects/:projectId/planning`
- Accessible from project detail page via "Planning Agent" link
- Generate form with title + idea textarea
- Draft list with status badges
- Full structured output display
- Approve/Reject buttons for generated drafts

## Configuration

Set in `.env` or environment variables:

```env
LLM_PROVIDER=mock          # mock or openai
LLM_API_KEY=change-me      # Only needed for openai provider
LLM_BASE_URL=http://localhost:11434/v1
LLM_MODEL=llama3.2:1b
LLM_TIMEOUT_SECONDS=60
```

## Scope Boundaries

- No Design Agent
- No multi-agent orchestration
- No RAG or tool-calling
- No auto-creation of work items from approved plans
- Human approval required; no automatic system mutations
