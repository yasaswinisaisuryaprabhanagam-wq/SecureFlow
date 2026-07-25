# Security Test Agent MVP

## Overview

The Security Test Agent reviews the approved SDLC artifact chain and generates a structured Security Test Plan. It operates after Milestone 8's Test Plan Agent has produced an approved test plan.

## Architecture

```
Test Plan (approved) → Security Test Agent → Security Test Plan Artifact
```

### Input Chain
- Planning Draft (approved)
- Design Artifact (approved)
- Security Review (approved)
- Development Plan (approved)
- Code Review (approved, with gate=pass)
- Test Plan (approved)

### Output
A `SecurityTestPlanArtifact` containing:
- Readiness assessment
- Gap findings
- Security test suites with test cases
- Domain-specific test plans (auth, authz, input validation, data protection, audit, secrets, dependencies, API, privacy, deployment)
- Abuse cases
- Traceability matrix
- Manual validation items

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/test-plans/{plan_id}/security-test-plans/generate` | Generate security test plan |
| GET | `/api/projects/{project_id}/security-test-plans` | List security test plans |
| GET | `/api/security-test-plans/{id}` | Get detail |
| POST | `/api/security-test-plans/{id}/approve` | Approve |
| POST | `/api/security-test-plans/{id}/reject` | Reject |

## LLM Provider

- Mock provider used in tests (returns deterministic JSON)
- OpenAI-compatible provider for production
- System prompt with 37 security rules + anti-injection guard

## Security Focus Detection

The agent analyzes the diff to identify security-relevant files:
- Authentication (auth/, jwt, token, session)
- Authorization (permissions, roles, rbac)
- API/routing (router.py, endpoints)
- Data models (models.py, schemas.py)
- Configuration (config, .env, settings)
- Dependencies (requirements.txt, package.json)
- Audit logging (audit/)
- Database migrations (alembic/, migrations/)
- Security modules (security/, crypto)
- Privacy (privacy, gdpr, pii)
- Deployment (Dockerfile, docker-compose, k8s)

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|

## MVP Scope Constraints

The Milestone 9 Security Test Agent MVP is **planning-only**:

- **No automatic security test writing**: The agent does not create or modify test files.
- **No automatic security test execution**: The agent does not run any tests.
- **No scanner execution**: The agent does not invoke SAST, DAST, or dependency scanners.
- **No scanner-result claims**: The output never claims scanners were run or that results were observed.
- **No coverage measurement**: The agent does not measure or claim code coverage.
- **No file creation from output**: No source files, test files, migrations, branches, commits, or PRs are created from the agent output.

Suggested test files and recommended commands are informational only and are never executed automatically.

## Diff Hash Matching

The system enforces diff consistency across the artifact chain:

1. The submitted diff is hashed with SHA-256.
2. The hash is compared against the Test Plan's `diff_hash` — must match.
3. The hash is compared against the Code Review's `diff_hash` — must match.
4. If either hash mismatches, readiness is `blocked` and generation is prevented **before** the LLM is called.

This ensures the Security Test Plan always refers to the exact same code changes that were reviewed and tested.
| `SECURITY_TEST_AGENT_PROMPT_VERSION` | v1 | Prompt version for traceability |
| `SECURITY_TEST_AGENT_MAX_DIFF_CHARS` | 60000 | Maximum diff size |
