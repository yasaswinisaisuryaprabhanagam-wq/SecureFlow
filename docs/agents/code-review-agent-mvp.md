# Code Review Agent — MVP

## Overview

The Code Review Agent is an AI-powered tool that reviews a user-provided unified diff against an approved Development Plan and related project artifacts (Planning, Design, Security Review). It produces a structured **Code Review Artifact** with findings, alignment assessments, a gate result, and actionable recommendations.

**This MVP does not modify code.** It creates a Code Review Artifact only.

## Key Constraints

- Requires an **approved** Development Plan
- Gate result is computed **deterministically** (not by LLM)
- Only reviews with `gate_result == "pass"` can be approved
- Diff safety precheck blocks LLM invocation if sensitive patterns detected
- No code modification, patch creation, file/branch/commit/PR creation
- Diff text is NOT stored by default (`CODE_REVIEW_STORE_DIFF_TEXT=false`)
- Diff hash is always stored for traceability

## Flow

1. User selects an approved Development Plan
2. User provides a title and pastes a unified diff
3. System validates the diff (format, size, safety)
4. If safety precheck fails → artifact created with `status=failed`, `gate_result=blocked`
5. LLM generates structured review output
6. System deterministically computes gate result
7. Artifact stored; user can approve (if pass) or reject

## Gate Logic

| Condition | Gate Result |
|-----------|-------------|
| Any blocker-severity finding | `blocked` |
| Any major-severity finding | `changes_requested` |
| Any checklist gap | `changes_requested` |
| Any `needs_human_review` checklist item | `needs_human_review` |
| Otherwise | `pass` |

## LLM Output Structure

- `summary` — Brief description of changes
- `overall_assessment` — Risk level + rationale
- `findings[]` — Issues found with severity, category, file, line
- `acceptance_criteria_alignment[]` — Coverage of AC items
- `development_plan_alignment` — Alignment with dev plan
- `security_review_alignment` — Security posture alignment
- `test_assessment` — Test coverage evaluation
- `review_checklist` — Pass/gap on standard areas
- `required_before_merge[]` — Mandatory fixes
- `recommended_followups[]` — Non-blocking suggestions

## Providers

- **Mock**: Returns 2 findings (minor + observation), all checklist pass, gate=pass
- **OpenAI-Compatible**: Calls configurable endpoint (Ollama, OpenAI, etc.)

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `CODE_REVIEW_AGENT_PROMPT_VERSION` | `v1` | Prompt template version |
| `CODE_REVIEW_MAX_DIFF_CHARS` | `60000` | Max diff characters before rejection |
| `CODE_REVIEW_STORE_DIFF_TEXT` | `false` | Whether to persist raw diff text |

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/development-plans/{id}/code-reviews/generate` | Generate review |
| GET | `/api/projects/{id}/code-reviews` | List reviews for project |
| GET | `/api/code-reviews/{id}` | Get review detail |
| POST | `/api/code-reviews/{id}/approve` | Approve (requires pass) |
| POST | `/api/code-reviews/{id}/reject` | Reject review |
