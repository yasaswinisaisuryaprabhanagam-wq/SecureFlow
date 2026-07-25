# Security Review Output Security

## Threat Model

The Security Design Review Agent accepts LLM output and stores it. This creates several security concerns:

### 1. Prompt Injection in Design Artifacts

**Threat**: A malicious design artifact could contain instructions that manipulate the LLM's review output.

**Mitigations**:
- System prompt includes anti-injection clause
- Gate result computed server-side (never trusted from LLM)
- LLM output validated against strict Pydantic schema
- Invalid output results in `status="failed"` (not stored as valid review)

### 2. Schema Bypass

**Threat**: LLM produces output that passes schema validation but contains misleading security assessments.

**Mitigations**:
- Pydantic strict validation with enums for categories/severities
- Required fields enforced (non-empty strings)
- Gate logic independent of LLM's self-assessment
- Human approval required before proceeding

### 3. Information Disclosure

**Threat**: API responses could leak secrets or internal configuration.

**Mitigations**:
- API key and JWT secrets excluded from all responses
- `output_json` stored as TEXT, only deserialized on read
- No raw LLM prompts exposed in API responses
- Provider/model/prompt_version exposed for auditability (not secrets)

### 4. Ownership Isolation (IDOR Prevention)

**Threat**: User B accesses User A's security reviews.

**Mitigations**:
- All queries filter by `owner_id` from JWT token
- Project ownership verified before listing reviews
- Design artifact ownership verified before generation
- 404 returned (not 403) to prevent enumeration

### 5. State Manipulation

**Threat**: Client sends extra fields to override server-computed values.

**Mitigations**:
- Request schema (`GenerateSecurityReviewRequest`) only accepts `title`
- `owner_id`, `output_json`, `gate_result` set server-side only
- Status transitions enforced (only `generated` → approved/rejected)
- Cannot approve a `fail` gate review

## Test Coverage

See `backend/tests/test_security_reviews_security.py` — 9 test cases covering:
- Cross-user access prevention (view, list, approve, reject, generate)
- Unauthenticated access returns 401/403
- Client cannot inject owner_id/output_json/gate_result
- Status transition enforcement
