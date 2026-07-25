# Milestone 7 — Code Review Agent

## Product Summary

Milestone 7 introduces the Code Review Agent, an AI-powered tool that reviews unified diffs against the project's approved Development Plan and related artifacts. It produces a structured Code Review Artifact containing findings, alignment assessments, and a deterministic quality gate.

## User Story

> As a developer, I want to submit a unified diff for AI-powered code review against my approved development plan, so that I receive structured feedback on code quality, security, and plan alignment before merging.

## Features

### Generate Code Review
- Select an approved Development Plan
- Provide a title and paste unified diff
- AI analyzes diff against planning, design, security review, and development plan
- Structured output with findings, alignment, and checklist
- Deterministic gate result (pass/changes_requested/blocked/needs_human_review)

### Diff Safety Precheck
- Automatically scans for secrets before LLM processing
- Blocks reviews containing leaked credentials
- Protects against accidental secret exposure

### Gate & Approval Workflow
- Only passing reviews can be approved
- Any generated review can be rejected
- Gate logic enforced server-side

### Frontend Dashboard
- Form to generate reviews with plan selection
- Badge display for gate result and max severity
- Full findings table grouped by severity
- Alignment sections (acceptance criteria, dev plan, security, tests)
- Review checklist with status badges
- Required before merge and recommended followups

## Acceptance Criteria Summary

1. Development Plan must be approved before code review
2. Unified diff validated for format, size, and safety
3. LLM produces structured review output
4. Gate result computed deterministically
5. Only gate_result=pass allows approval
6. Diff text not stored by default
7. Diff hash always stored for traceability
8. Safety precheck blocks LLM call on secret detection
9. All form controls have visible labels
10. Badges use text, not color-only indicators

## Technical Architecture

- Backend: FastAPI router → service → agent → LLM provider
- Frontend: React page with typed API client
- Database: CodeReviewArtifact model with indexed fields
- Config: Environment-variable-driven settings
