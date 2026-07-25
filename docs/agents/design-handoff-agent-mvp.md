# Design Handoff Agent — MVP Specification

## Overview
The Design Handoff Agent converts an **approved** Planning Draft into a structured technical design artifact. It produces architecture decisions, component breakdowns, API contracts, data models, security design, threat models, implementation plans, and testing strategies.

## Prerequisites
- An approved Planning Draft (status = `approved`)
- User must own the project containing the planning draft

## Workflow
1. User selects an approved planning draft
2. Provides a title for the design artifact
3. Agent generates a structured design document via LLM
4. User reviews the generated design
5. User approves or rejects the artifact

## Key Constraint
**Design artifacts can ONLY be generated from approved planning drafts.** Attempting to generate from a draft with any other status (generated, rejected) returns HTTP 400.

## API Endpoints

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/api/planning-drafts/{draft_id}/design-artifacts/generate` | Generate design from approved draft |
| GET | `/api/projects/{project_id}/design-artifacts` | List artifacts for a project |
| GET | `/api/design-artifacts/{artifact_id}` | Get artifact detail |
| POST | `/api/design-artifacts/{artifact_id}/approve` | Approve a generated artifact |
| POST | `/api/design-artifacts/{artifact_id}/reject` | Reject a generated artifact |

## Output Schema
The `DesignAgentOutput` schema includes:
- `summary` — High-level design summary
- `architecture_overview` — Style, decisions, tradeoffs
- `components` — System components with layers and dependencies
- `api_contracts` — API endpoint specifications
- `data_model` — Entity definitions with fields and relationships
- `security_design` — Auth, authorization, validation, audit rules
- `threat_model` — STRIDE-based threat analysis
- `implementation_plan` — Ordered implementation steps
- `testing_strategy` — Unit, integration, security, accessibility tests
- `deployment_notes` — Config, migrations, rollback, monitoring
- `open_questions` — Unresolved design decisions
- `development_handoff` — First task, file list, sequence, done criteria

## Status Lifecycle
```
generated → approved
generated → rejected
failed (on LLM error)
```

## Security
- All endpoints require JWT authentication
- Ownership isolation enforced (project owner only)
- Prompt injection defenses in system prompt
- Audit logging on all state-changing operations
- No API keys or secrets in output
