# SecureFlow — Initial Threat Model

## Overview

This document identifies initial threats for SecureFlow MVP and the planned mitigations.

## Assets

| Asset | Sensitivity | Description |
|-------|-------------|-------------|
| User credentials | Critical | Email + password hash |
| JWT tokens | High | Bearer tokens granting API access |
| Project data | Medium | User's project plans and work items |
| Planning drafts | Medium | AI-generated planning artifacts |
| Audit logs | High | Records of sensitive actions |

## Threat Categories (STRIDE)

### Spoofing (Identity)

| Threat | Impact | Mitigation |
|--------|--------|-----------|
| Attacker uses stolen credentials | High | Bcrypt hashing, JWT expiration, future: rate limiting |
| Attacker forges JWT | Critical | Strong secret key, algorithm validation, short expiry |
| Brute force login | Medium | Future: rate limiting, account lockout |

### Tampering (Data Integrity)

| Threat | Impact | Mitigation |
|--------|--------|-----------|
| SQL injection | Critical | SQLAlchemy ORM with parameterized queries |
| Modify another user's project | High | Server-side ownership checks on all mutations |
| Tamper with audit logs | High | Audit logs are append-only, no user-facing delete API |

### Repudiation (Deniability)

| Threat | Impact | Mitigation |
|--------|--------|-----------|
| User denies action | Medium | Audit trail with timestamps and user IDs |
| Agent output attribution unclear | Medium | Agent outputs tagged with requesting user and timestamp |

### Information Disclosure

| Threat | Impact | Mitigation |
|--------|--------|-----------|
| Error messages leak internals | Medium | Safe error responses, no stack traces in production |
| Unauthorized data access | High | Ownership checks, authorization middleware |
| Secrets in source code | Critical | .env files, .gitignore, no hardcoded secrets |

### Denial of Service

| Threat | Impact | Mitigation |
|--------|--------|-----------|
| API flooding | Medium | Future: rate limiting, request size limits |
| Large payload attacks | Medium | Pydantic validation with field size limits |

### Elevation of Privilege

| Threat | Impact | Mitigation |
|--------|--------|-----------|
| User accesses admin functions | High | Role-based checks (future), ownership enforcement |
| Agent exceeds scope | Medium | Strict agent scope definitions, approval gates |

## Accepted Risks (MVP)

1. No rate limiting in MVP (planned for post-MVP)
2. No email verification (planned for post-MVP)
3. No password reset flow (planned for post-MVP)
4. Single-user focus (no team sharing in MVP)

## Review Schedule

This threat model should be reviewed at each milestone to incorporate new features and their threats.
