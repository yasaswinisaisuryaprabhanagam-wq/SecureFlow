# Code Review Agent — Security

## Threat Model

### Input Threats

1. **Prompt Injection via Diff** — Malicious instructions embedded in diff text attempting to manipulate LLM output
2. **Sensitive Data Exposure** — Diffs containing secrets, keys, or credentials
3. **Oversized Diffs** — Denial-of-service via extremely large diff payloads

### Mitigations

| Threat | Mitigation |
|--------|-----------|
| Prompt Injection | System prompt includes explicit anti-injection rules; user content clearly delimited |
| Sensitive Data in Diff | Diff Safety Precheck scans for 7 sensitive patterns before LLM invocation |
| Oversized Diffs | Hard limit on diff size (`CODE_REVIEW_MAX_DIFF_CHARS`, default 60000) |
| Unauthorized Access | JWT auth required; ownership enforced on all endpoints |
| Cross-user Access | Project ownership validation on every operation |
| Stored Diff Leakage | Diff text NOT stored by default; only diff hash kept |
| LLM Output Manipulation | Gate result computed deterministically server-side, not from LLM |

## Authentication & Authorization

- All endpoints require valid JWT
- Generate requires: user owns the project, development plan is approved
- Approve/Reject requires: user owns the review artifact
- List scoped to project ownership

## Diff Safety Precheck

Scans added lines (`+` prefixed) for:
- Private keys (RSA, EC, etc.)
- Hardcoded passwords
- API keys / tokens
- JWT tokens
- Database URLs with credentials
- .env file content patterns
- Cloud provider secrets

If detected: artifact created with `status=failed`, `gate_result=blocked`, no LLM call made, diff text NOT stored.

## Rate Limiting

- Inherits global rate limiting middleware
- Code review generation is computationally expensive (LLM call)
- Standard rate limits apply

## Data Handling

- Diff hash (SHA-256) always stored for audit traceability
- Raw diff text storage controlled by configuration
- Diff text excluded from list endpoint responses
- Audit log entry created for each generation
