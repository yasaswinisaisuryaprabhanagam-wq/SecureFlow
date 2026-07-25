# Development Agent

## Role

Generates structured Development Plans from approved planning, design, and security review artifacts. Does not write or modify source code.

## Inputs

- Approved Planning Draft (from Planning Agent)
- Approved Design Artifact (from Design Agent)
- Approved Security Review (from Security Review Agent, gate pass or conditional_pass)

## Outputs

A **Development Plan Artifact** containing:
- Readiness summary (status + rationale)
- Implementation scope (in-scope / out-of-scope)
- Work breakdown (typed, estimated tasks with dependencies)
- File change plan (paths, change types, risk levels)
- Backend plan, frontend plan, API plan, database plan
- Security implementation plan
- QA/test plan
- Implementation sequence (ordered steps with commands and validation)
- Review checklist
- Definition of done

## Readiness Gate

Before invoking the LLM, a deterministic readiness check runs:
- Planning must be approved
- Design must be approved
- Security review must be approved with gate pass or conditional_pass

If blocked, the agent returns an error without calling the LLM.

## Security Constraints

- All operations owner-scoped (JWT auth required)
- LLM readiness assessment is stored but not trusted for gating
- Anti-injection rules in system prompt
- Strict Pydantic validation of LLM output
- No code execution from generated plans

## Status Lifecycle

```
generated → approved
generated → rejected
```

## API

- `POST /api/security-reviews/{id}/development-plans/generate`
- `GET /api/projects/{id}/development-plans`
- `GET /api/development-plans/{id}`
- `POST /api/development-plans/{id}/approve`
- `POST /api/development-plans/{id}/reject`
