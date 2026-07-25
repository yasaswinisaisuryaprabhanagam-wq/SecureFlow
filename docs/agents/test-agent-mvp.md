# Test Agent MVP — Architecture & Design

## Overview

The Test Agent MVP (Milestone 8) generates structured **Test Plan Artifacts** from an approved, passing Code Review and its matching unified diff. It does **not** write, modify, or execute test code.

## Key Constraints

1. Code Review must be **approved** AND `gate_result == "pass"`
2. Submitted `diff_hash` must match the Code Review's `diff_hash`
3. Readiness is computed **deterministically** (not by the LLM)
4. Only `ready_for_test_authoring` or `conditional_ready` plans can be approved
5. `blocked` and `needs_human_review` readiness cannot be approved
6. Reuses `code_reviews/diff_parser.py` (no duplication)
7. No test writing, no test execution, no file creation from output
8. Mock provider returns valid `TestAgentOutput` JSON

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Frontend (React)                       │
│  TestPlansPage.tsx → api/testPlans.ts → Backend API     │
└─────────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────┐
│                 Backend (FastAPI)                         │
│                                                          │
│  test_plans/router.py                                   │
│    POST /api/code-reviews/{id}/test-plans/generate      │
│    GET  /api/projects/{id}/test-plans                   │
│    GET  /api/test-plans/{id}                            │
│    POST /api/test-plans/{id}/approve                    │
│    POST /api/test-plans/{id}/reject                     │
│                                                          │
│  test_plans/service.py                                  │
│    → readiness.py (deterministic gate)                  │
│    → coverage_focus.py (heuristic from diff)            │
│    → agents/test_agent.py (orchestrator)                │
│        → test_agent_prompts.py                          │
│        → test_agent_parser.py                           │
│        → test_agent_schemas.py (Pydantic)               │
│                                                          │
│  Shared: code_reviews/diff_parser.py                    │
│  Model: models.py → TestPlanArtifact                    │
└─────────────────────────────────────────────────────────┘
```

## Data Flow

1. User submits `title` + `diff_text` against an approved Code Review
2. Service parses diff (reuses `parse_unified_diff` + `summarize_parsed_diff`)
3. Service computes `diff_hash` from submitted diff
4. Service evaluates readiness deterministically:
   - Code review approved? Gate = pass? Hash match? Dev plan approved?
5. If blocked → store failed artifact + audit log, return immediately
6. If ready/conditional → run Test Agent LLM call
7. Agent produces structured `TestAgentOutput` JSON
8. Store artifact with output, readiness result, audit log
9. User can approve/reject generated plans

## LLM Provider Pattern

- `MockTestLLMProvider` — returns valid deterministic output for dev/tests
- `OpenAICompatibleTestLLMProvider` — calls OpenAI-compatible API
- Protocol: `async def generate_test_plan(system_prompt, user_prompt) -> str`

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `TEST_AGENT_PROMPT_VERSION` | `v1` | Prompt version for traceability |
| `TEST_AGENT_MAX_DIFF_CHARS` | `60000` | Max diff size allowed |
