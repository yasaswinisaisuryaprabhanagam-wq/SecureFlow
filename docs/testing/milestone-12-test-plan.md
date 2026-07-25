# Milestone 12 Test Plan

## Test Files

| File | Tests | Coverage |
|------|-------|----------|
| `test_agent_execution_proposal.py` | 9 | Proposal logic: executable/non-executable, inputs, prerequisites, security notes |
| `test_agent_execution_input_requirements.py` | 10 | Input requirements per action type, validation |
| `test_agent_execution_validation.py` | 12 | Approval/execution/rejection/cancellation validation, client restrictions |
| `test_agent_execution_stale_check.py` | 6 | Stale detection: action change, blocked, human review, safe reasons |
| `test_agent_execution_executor.py` | 13 | All 8 specialist dispatchers, linking, failure, artifact status, unsupported actions |
| `test_agent_execution_api.py` | 25 | API endpoints: auth, propose, update, approve, reject, execute, cancel, list, view, audit |
| `test_agent_execution_security.py` | 7 | Cross-user isolation: view, list, approve, reject, execute, cancel, update inputs |

**Total: 82 new tests**

## Categories

### Unit Tests (no DB)
- Proposal, input requirements, validation, stale check

### Mock Tests (mocked specialist services)
- Executor tests

### Integration Tests (in-memory SQLite)
- API, security tests

## Frontend
- `npm run build` — TypeScript compilation + Vite build
