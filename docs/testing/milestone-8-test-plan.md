# Milestone 8 Test Plan

## Test Files

| File | Purpose | Count |
|------|---------|-------|
| `test_test_agent_schema.py` | Pydantic schema validation | ~15 tests |
| `test_test_agent_parser.py` | LLM output parsing | ~8 tests |
| `test_test_readiness.py` | Deterministic readiness gate | ~12 tests |
| `test_test_coverage_focus.py` | Diff-based coverage heuristic | ~10 tests |
| `test_test_plans_api.py` | Full API endpoint tests | ~24 tests |
| `test_test_plans_security.py` | Cross-user isolation | ~6 tests |

## Test Coverage Areas

### Schema Tests (`test_test_agent_schema.py`)
- Minimal valid output parses
- Required fields rejected when empty
- Invalid enum values rejected
- All readiness statuses accepted
- Test suites with cases validate
- Traceability entries validate
- Model dump roundtrip

### Parser Tests (`test_test_agent_parser.py`)
- Valid JSON parses correctly
- JSON in code fences extracted
- JSON with surrounding text extracted
- Empty input raises TestAgentParseError
- Invalid JSON raises error
- Wrong schema raises validation error

### Readiness Tests (`test_test_readiness.py`)
- All approved → ready_for_test_authoring
- Code review not approved → blocked
- Gate not pass → blocked
- Diff hash mismatch → blocked
- Dev plan not approved → blocked
- Optional artifacts not approved → conditional_ready (warnings)
- Multiple blockers reported
- None optional statuses → no warnings
- Blocked does not allow approval

### Coverage Focus Tests (`test_test_coverage_focus.py`)
- Backend router → api_focus + backend_focus
- Backend service → backend_focus
- Backend model → database_focus
- Frontend page → frontend_focus
- Test file → test_focus
- Config file → config_focus
- Multiple files categorized
- Empty diff → empty focus
- Security file → security_focus

### API Tests (`test_test_plans_api.py`)
- Generate succeeds with approved code review
- Generated plan has readiness ready
- Unapproved review → failed plan (blocked)
- Mismatched diff hash → failed plan (blocked)
- Nonexistent review → 404
- Empty title → 422
- Empty diff → 422
- List test plans
- List for nonexistent project → 404
- Get test plan detail
- Get nonexistent plan → 404
- Approve generated plan
- Approve already approved → 400
- Approve failed plan → 400
- Reject generated plan
- Reject already approved → 400
- No auth → 401
- Audit logs created/approved/rejected

### Security Tests (`test_test_plans_security.py`)
- User B cannot view User A plan
- User B cannot list User A plans
- User B cannot approve User A plan
- User B cannot reject User A plan
- User B cannot generate on User A review
- Invalid token → 401

## Running Tests

```bash
cd backend
.\.venv\Scripts\Activate.ps1
pytest tests/test_test_agent_schema.py tests/test_test_agent_parser.py tests/test_test_readiness.py tests/test_test_coverage_focus.py tests/test_test_plans_api.py tests/test_test_plans_security.py -v
```
