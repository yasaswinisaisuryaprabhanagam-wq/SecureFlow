# Development Agent Security

## Authentication & Authorization

- All endpoints require JWT authentication (`get_current_user` dependency)
- Owner-scoped: only the user who generated the plan can view, approve, or reject it
- 401 returned for missing/invalid tokens
- 404 returned for plans belonging to other users (no information leakage)

## Input Validation

- `title` field required, validated via Pydantic schema
- `review_id` path parameter validated as existing and owned
- Security review must be approved with gate `pass` or `conditional_pass`
- Planning and design artifacts must be approved

## Readiness Gate

The readiness evaluation is **deterministic** — it does not trust LLM output for gating decisions:
1. Checks planning draft status
2. Checks design artifact status
3. Checks security review status and gate result
4. Returns `blocked` if any prerequisite fails

This prevents prompt injection from bypassing security requirements.

## LLM Security

- System prompt includes anti-injection rules
- Prompt versioning for auditability (`prompt_version` field)
- LLM readiness assessment stored but **not used for gating**
- Raw LLM output parsed and validated against strict Pydantic schemas
- Parse failures result in `error` status, not partial execution

## Status Transitions

```
generated → approved
generated → rejected
```

No other transitions are allowed. Double-approve and double-reject are rejected with 400.

## Data Isolation

- Plans are filtered by `owner_id` in all queries
- No admin/cross-user access in MVP
- Audit timestamps recorded: `created_at`, `approved_at`, `rejected_at`

## Rate Limiting

Inherits application-level `RateLimitMiddleware` for all endpoints.
