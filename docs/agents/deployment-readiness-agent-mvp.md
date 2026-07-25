# Deployment Readiness Agent — MVP

## Overview

The Deployment Readiness Agent reviews the full approved SDLC artifact chain and generates a structured Deployment Readiness Plan. It does **not** deploy, execute commands, run tests, run scanners, run builds, or perform health checks.

## Scope

- Input: Approved Security Test Plan (with gate="ready"), unified diff, target environment, release notes
- Output: Structured JSON plan describing what to validate and prepare **before** deployment
- No automatic deployment or command execution in MVP

## Prerequisites

- Approved Planning Draft
- Approved Design Artifact
- Approved Security Review
- Approved Development Plan
- Approved Code Review (gate_result="pass")
- Approved Test Plan
- Approved Security Test Plan (plan_gate_result="ready")
- Matching diff hash across: Code Review, Test Plan, Security Test Plan, and submitted diff

## Diff Hash Matching

The system verifies that the submitted diff SHA-256 hash matches:
1. The Code Review artifact's stored diff hash
2. The Test Plan artifact's stored diff hash
3. The Security Test Plan artifact's stored diff hash

If any hash mismatches, generation is **blocked** before any LLM call is made. This ensures all artifacts in the chain analyzed the same code changes.

## Deterministic Readiness Model

The readiness evaluator (`deployment_readiness/readiness.py`) checks:
- All upstream artifacts are approved
- Code Review gate is "pass"
- Security Test Plan gate is "ready"
- Diff hashes match across the chain

Results:
- `ready_for_release_preparation`: All checks pass
- `blocked`: One or more checks fail (generation is prevented)

This is **deterministic** — it does not trust LLM output for this decision.

## Deterministic Deployment Gate Model

The gate evaluator (`deployment_readiness/gate.py`) analyzes the **parsed LLM output** deterministically:

| Condition | Gate Result |
|-----------|-------------|
| Blocker-severity finding | `blocked` |
| High/medium finding with `required_before_deployment=true` | `changes_requested` |
| Required checklist item missing instructions | `changes_requested` |
| `human_review_required=true` or `manual_dba_review_needed=true` | `needs_human_review` |
| None of the above | `ready` |

The gate result is **computed by backend logic**, not blindly trusted from the LLM output.

## No Automatic Deployment or Command Execution

The Deployment Readiness Agent MVP:
- Does NOT deploy code or infrastructure
- Does NOT execute any commands (build, test, scan, or otherwise)
- Does NOT run health checks
- Does NOT claim tests passed, scanners passed, builds succeeded, or deployment succeeded
- Does NOT create files, branches, commits, PRs, releases, or tags
- Does NOT modify source code
- Does NOT create infrastructure or cloud resources

Recommended commands in the output are **suggestions only** for human operators.

## No Test/Scanner/Build/Deployment Result Claims

The agent's system prompt explicitly prohibits:
- Claiming commands were run (Rule 12)
- Claiming tests passed (Rule 13)
- Claiming scanners passed (Rule 14)
- Claiming deployment succeeded (Rule 15)
- Claiming health checks passed (Rule 16)
- Claiming builds passed (Rule 17)

The deployment focus heuristic only categorizes changed files by path — it does not execute anything.

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/security-test-plans/{id}/deployment-readiness/generate` | Generate from approved STP |
| GET | `/api/projects/{id}/deployment-readiness` | List artifacts for project |
| GET | `/api/deployment-readiness/{id}` | Get artifact detail |
| POST | `/api/deployment-readiness/{id}/approve` | Approve (requires gate=ready) |
| POST | `/api/deployment-readiness/{id}/reject` | Reject |

## Security

- All endpoints require JWT authentication
- Artifacts are project-scoped and user-owned
- Cross-user access returns 404
- Client cannot set: `owner_id`, `output_json`, `readiness_result`, `deployment_gate_result`, `code_review_gate_result`, `security_test_plan_gate_result`
- Audit logs do not contain secrets, API keys, raw stack traces, full diff text, or full LLM outputs
