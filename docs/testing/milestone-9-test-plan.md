# Milestone 9 Test Plan

## Test Coverage

### Unit Tests (54 tests)

| File | Tests | Coverage |
|------|-------|----------|
| `test_security_test_agent_schema.py` | 15 | Schema validation, enums, field constraints |
| `test_security_test_agent_parser.py` | 8 | JSON extraction, error handling, edge cases |
| `test_security_test_readiness.py` | 14 | All readiness states, multiple blocker scenarios |
| `test_security_test_gate.py` | 8 | Gate evaluation, severity precedence |
| `test_security_test_focus.py` | 11 | File categorization by path patterns |

### Integration Tests (24 tests)

| File | Tests | Coverage |
|------|-------|----------|
| `test_security_test_plans_api.py` | 18 | CRUD operations, validation, audit logging |
| `test_security_test_plans_security.py` | 6 | Cross-user isolation, auth enforcement |

## Key Test Scenarios

- Full chain generation (project → ... → security test plan)
- Unapproved test plan blocks generation
- Diff hash mismatch detection
- Empty/invalid input rejection
- Approval/rejection state machine
- Cross-user data isolation (5 scenarios)
- Audit log creation for all mutations
- Authentication required for all endpoints

## Running Tests

```bash
cd backend
.\.venv\Scripts\Activate.ps1
python -m pytest tests/test_security_test_agent_schema.py tests/test_security_test_agent_parser.py tests/test_security_test_readiness.py tests/test_security_test_gate.py tests/test_security_test_focus.py tests/test_security_test_plans_api.py tests/test_security_test_plans_security.py -v
```

## Total: 507 tests passing (429 M0-M8 + 78 M9)
