# Orchestrator Agent Security Model

## Threat Model

### Trust Boundaries

1. **Deterministic state is authoritative** — LLM guidance is advisory only
2. **LLM output cannot alter gates** — Gate computation is deterministic from artifact chain
3. **No cross-user access** — All queries join on project owner_id
4. **No privilege escalation** — The Orchestrator cannot approve, reject, or modify specialist artifacts

### Attack Vectors Mitigated

| Vector | Mitigation |
|--------|------------|
| LLM prompt injection | System prompt includes anti-injection warning; LLM output validated against strict schema |
| Cross-user data access | All DB queries filter by owner_id; ownership checked at service layer |
| Client-side gate manipulation | Client cannot set current_stage, gate_result, state_json, or output_json |
| Audit log poisoning | Audit logs exclude full output_json and state_json; no API keys in metadata |
| Snapshot tampering | Snapshot status transitions are validated server-side |

### Input Validation

- Title: 1-300 chars, validated by Pydantic schema
- Project ID: validated via DB lookup + ownership check
- Snapshot ID: validated via DB lookup + ownership check (joins Project table)
- LLM output: parsed against `OrchestratorGuidanceOutput` Pydantic schema; fallback on parse failure

### Output Sanitization

- API responses never include API keys
- Audit log metadata excludes state_json and output_json
- LLM context is truncated to prevent information leakage

## OWASP Top 10 Coverage

| Category | Status |
|----------|--------|
| A01 Broken Access Control | Mitigated — owner_id filtering on all queries |
| A02 Cryptographic Failures | N/A — no new crypto; JWT from existing auth |
| A03 Injection | Mitigated — parameterized queries via SQLAlchemy ORM |
| A04 Insecure Design | Mitigated — deterministic-first architecture |
| A05 Security Misconfiguration | Mitigated — mock provider default; no secrets in responses |
| A07 Auth Failures | Mitigated — JWT auth required on all endpoints |
| A08 Data Integrity | Mitigated — audit logs, server-side status transitions |
| A09 Logging Failures | Mitigated — audit logs for all state changes |
