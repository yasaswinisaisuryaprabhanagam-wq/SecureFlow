# SDLC Orchestrator Agent — MVP Specification

## Purpose

The SDLC Orchestrator Agent evaluates the current state of a project's Software Development Life Cycle (SDLC) and produces a deterministic assessment of lifecycle progress, gate status, and recommended next actions. It coordinates lifecycle stages but does NOT execute, approve, or modify any specialist artifacts.

## Core Principles

1. **Deterministic First** — All stage evaluation, gate computation, and action recommendations are computed deterministically from the artifact chain. LLM output is advisory only.
2. **No Side Effects** — The Orchestrator does not run other agents, approve artifacts, execute commands, deploy software, or edit code.
3. **Ownership Isolation** — All queries and mutations are scoped to the authenticated user's projects.
4. **Audit Trail** — Every snapshot generation, acknowledgement, and archival is logged.

## Architecture

```
Artifact Chain → State Evaluator → Gate Evaluator → Action Recommender → Snapshot
                                                                          ↓
                                                               (Optional) LLM Guidance
```

### Components

| Component | File | Responsibility |
|-----------|------|----------------|
| Artifact Chain Builder | `app/orchestration/chain.py` | Walks all 8 SDLC stage tables, builds canonical chain |
| State Evaluator | `app/orchestration/state.py` | Determines current_stage, lifecycle_status, completion_percent |
| Gate Evaluator | `app/orchestration/gate.py` | Computes deterministic gate: release_ready, blocked, needs_human_review, can_continue |
| Action Recommender | `app/orchestration/actions.py` | Builds next_recommended_action, available_actions, blocked_actions with routes |
| Service | `app/orchestration/service.py` | Coordinates components, saves snapshots, creates audit logs |
| Router | `app/orchestration/router.py` | 6 REST endpoints |
| LLM Provider | `app/agents/llm_provider.py` | Mock + OpenAI-compatible providers |
| Prompts | `app/agents/orchestrator_prompts.py` | System + user prompt templates |
| Parser | `app/agents/orchestrator_parser.py` | Validates LLM JSON output against schema |
| Schemas | `app/agents/orchestrator_schemas.py` | Pydantic models for LLM guidance output |

## SDLC Stages (in order)

1. **Planning** — Planning draft artifact
2. **Design** — Design artifact (linked to planning)
3. **Security Review** — Security design review (linked to design), gate: pass/fail
4. **Development Plan** — Development plan (linked to design)
5. **Code Review** — Code review artifact (linked to dev plan), gate: pass/needs_revision/fail
6. **Test Plan** — Test plan artifact (linked to code review)
7. **Security Test Plan** — Security test plan, gate: ready/not_ready
8. **Deployment Readiness** — Deployment readiness artifact, gate: ready/not_ready

## Gate Model

| Gate Result | Condition |
|-------------|-----------|
| `release_ready` | All 8 stages approved, all gates satisfied |
| `blocked` | Security review gate=fail, or code review gate≠pass (when approved), or STP/DR gate≠ready (when approved) |
| `needs_human_review` | Ambiguous artifact chain (multiple generated artifacts for same stage) |
| `can_continue` | Default — project can proceed to next action |

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/projects/{id}/orchestration/state` | Deterministic state (no snapshot) |
| POST | `/api/projects/{id}/orchestration/snapshots/generate` | Generate snapshot |
| GET | `/api/projects/{id}/orchestration/snapshots` | List snapshots |
| GET | `/api/orchestration/snapshots/{id}` | Get snapshot detail |
| POST | `/api/orchestration/snapshots/{id}/acknowledge` | Acknowledge snapshot |
| POST | `/api/orchestration/snapshots/{id}/archive` | Archive snapshot |

## Snapshot Lifecycle

```
generated → acknowledged → archived
generated → archived
```

- Only "generated" snapshots can be acknowledged
- Only "generated" or "acknowledged" snapshots can be archived
- Archived snapshots cannot be modified

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `ORCHESTRATOR_AGENT_PROMPT_VERSION` | `v1` | Prompt version for LLM guidance |
| `ORCHESTRATOR_USE_LLM_GUIDANCE` | `true` | Whether to call LLM for advisory guidance |
