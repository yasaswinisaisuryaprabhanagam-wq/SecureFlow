# Milestone 11 Test Plan — SDLC Orchestrator Agent

## Test Files

| File | Tests | Coverage Area |
|------|-------|---------------|
| `test_orchestrator_agent_schema.py` | 9 | Pydantic schema validation for LLM guidance output |
| `test_orchestrator_agent_parser.py` | 7 | LLM output parsing: clean JSON, fenced, surrounding text, invalid, fallback |
| `test_orchestration_chain.py` | 8 | Artifact chain building: empty, approved, generated, linked, ambiguity, cross-user |
| `test_orchestration_state.py` | 17 | State evaluation: all stage transitions, gate blocking, ambiguity, completion |
| `test_orchestration_gate.py` | 6 | Gate evaluation: release_ready, blocked, needs_human_review, can_continue, LLM isolation |
| `test_orchestration_actions.py` | 11 | Action recommendations: correct routes, blocked reasons, security notes |
| `test_orchestration_api.py` | 23 | API integration: auth, CRUD, ownership, audit logs, protected fields |
| `test_orchestration_security.py` | 6 | Cross-user isolation: view, list, acknowledge, archive, generate, state |

**Total: 86 tests** (previously: 585 from M0-M10)

## Test Categories

### Unit Tests (deterministic, no DB)
- Schema validation tests
- Parser tests
- State evaluator tests
- Gate evaluator tests
- Action recommender tests

### Integration Tests (in-memory SQLite)
- Chain builder tests (requires DB models)
- API tests (full HTTP client)
- Security isolation tests (full HTTP client, multi-user)

## Key Assertions

### Security
- Cross-user access returns 404 (not 403, to avoid information leakage)
- API responses never include API keys
- Audit log metadata excludes state_json and output_json
- Client cannot set protected fields (owner_id, state_json, output_json, current_stage, gate_result)

### Determinism
- Gate result is always computed from state, never from LLM
- LLM guidance labeled as advisory only
- State evaluation is pure function of artifact chain
- Completion percent calculated from approved stages only

### Lifecycle
- Snapshot status transitions validated (generated → acknowledged → archived)
- Invalid transitions rejected (re-acknowledge, re-archive)
- Audit logs created for every state change
