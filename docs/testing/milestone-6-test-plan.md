# Milestone 6 Test Plan

## Test Files

| File | Tests | Coverage Area |
|------|-------|---------------|
| `test_development_agent_schema.py` | 17 | Pydantic schema validation |
| `test_development_agent_parser.py` | 9 | LLM output parsing |
| `test_development_readiness.py` | 8 | Readiness gate logic |
| `test_development_plans_api.py` | 22 | API endpoint integration |
| `test_development_plans_security.py` | 6 | Authorization/isolation |

**Total: 62 tests (58 new + existing infrastructure)**

## Schema Tests (`test_development_agent_schema.py`)

- Valid full DevelopmentAgentOutput construction
- Empty/missing summary handling
- Missing required fields raise ValidationError
- Invalid enum values (readiness, work type, complexity, file change type, risk level, HTTP method)
- Valid enum values accepted
- Empty string rejection for required fields
- Implementation step validation
- Full output round-trip

## Parser Tests (`test_development_agent_parser.py`)

- Valid JSON extraction from plain text
- Fenced JSON extraction (```json blocks)
- JSON with surrounding text
- Empty input → DevelopmentParseError
- Whitespace-only input → DevelopmentParseError
- Invalid JSON → DevelopmentParseError
- Wrong schema (valid JSON, wrong structure) → DevelopmentParseError
- Missing required fields → DevelopmentParseError
- Extra fields (strict mode)

## Readiness Tests (`test_development_readiness.py`)

- All approved + gate pass → `ready`
- All approved + gate conditional_pass → `conditional_ready`
- Unapproved planning → `blocked`
- Unapproved design → `blocked`
- Unapproved review → `blocked`
- Gate fail → `blocked`
- Gate needs_human_review → `needs_human_review`
- LLM readiness assessment not trusted for gating

## API Tests (`test_development_plans_api.py`)

- Generate plan → 201 with output
- Readiness result stored on artifact
- Unapproved review → 400
- Non-existent review → 404
- Empty title → 422
- No auth → 401
- List plans returns owned only
- Get plan by ID
- Approve plan → status change
- Double approve → 400
- Reject plan → status change
- No API key when non-mock → error
- Bad provider → error
- Client cannot set server-generated fields
- Audit: generate records created_at
- Audit: approve records approved_at
- Audit: reject records rejected_at
- Approve only from generated status
- Reject only from generated status

## Security Tests (`test_development_plans_security.py`)

- User B cannot generate from User A's review
- User B cannot view User A's plan
- User B cannot list User A's plans
- User B cannot approve User A's plan
- User B cannot reject User A's plan
- No auth → 401/403 on all endpoints
