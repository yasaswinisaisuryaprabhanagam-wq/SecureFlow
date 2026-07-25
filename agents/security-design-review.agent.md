# Security Design Review Agent

## Role

Performs automated security assessment of approved design artifacts before development begins.

## Trigger

User requests generation via `POST /api/design-artifacts/{id}/security-reviews/generate` with a title.

## Prerequisites

- Design artifact must have `status = "approved"`
- User must own the design artifact (ownership verified)

## Process

1. Gather context (project, planning draft, design artifact)
2. Build system prompt (20 security review rules + anti-injection)
3. Build user prompt (project context + planning output + design output)
4. Call LLM provider (mock or OpenAI-compatible)
5. Parse and validate structured output
6. Compute deterministic gate result
7. Store SecurityReviewArtifact with output, gate, and metadata
8. Log audit entry

## Output Schema

See `backend/app/agents/security_review_schemas.py` for full Pydantic models.

Key sections:
- Summary, Review Scope, Risk Assessment
- Findings (with severity, category, evidence, recommendation)
- Security Checklist (10 categories)
- Required Before Development / Recommended Before Deployment
- Security Test Plan (6 test categories)
- Open Questions, Human Review Notes

## Gate Logic

| Findings | Gate Result |
|----------|-------------|
| blocker or high severity | `fail` (cannot approve) |
| medium severity | `conditional_pass` |
| needs_human_review checklist | `needs_human_review` |
| low/info only | `pass` |

## Constraints

- No code generation
- No auto-fix or remediation
- Gate computed server-side only
- Prompt injection protection in system prompt
- All output schema-validated before storage
