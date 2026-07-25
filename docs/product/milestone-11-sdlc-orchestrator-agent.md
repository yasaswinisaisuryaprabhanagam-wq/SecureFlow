# Milestone 11 — SDLC Orchestrator Agent MVP

## Summary

Milestone 11 introduces the SDLC Orchestrator Agent, which evaluates a project's lifecycle state across all 8 SDLC stages, computes deterministic stage gates, recommends next valid actions, and creates Orchestration Snapshot artifacts.

## Key Deliverables

### Backend
- `OrchestrationSnapshot` database model with full lifecycle (generated → acknowledged → archived)
- Deterministic artifact chain builder (`chain.py`) walking all 8 stage tables
- State evaluator (`state.py`) with stage progression and gate-aware blocking
- Gate evaluator (`gate.py`) returning release_ready / blocked / needs_human_review / can_continue
- Action recommender (`actions.py`) with 19 action templates, correct routes, blocked reasons
- Service layer with snapshot CRUD, audit logging, optional LLM guidance
- 6 REST API endpoints with JWT auth and ownership isolation
- LLM provider (mock + OpenAI-compatible) with structured prompt and parser
- Pydantic schemas for LLM guidance output validation

### Frontend
- OrchestrationPage with lifecycle progress bar, stage results, actions, security summary
- Snapshot management (generate, list, acknowledge, archive)
- Navigation integration from project detail page

### Tests
- 86 new tests across 8 test files covering:
  - Agent schema validation (9 tests)
  - Agent output parsing (7 tests)
  - Artifact chain building (8 tests)
  - State evaluation (17 tests)
  - Gate evaluation (6 tests)
  - Action recommendations (11 tests)
  - API integration (23 tests)
  - Cross-user security isolation (6 tests)

### Documentation
- Agent MVP specification
- Security model documentation
- Gate model documentation
- Product milestone documentation
- Test plan documentation
- Agent definition file

## Configuration
- `ORCHESTRATOR_AGENT_PROMPT_VERSION=v1`
- `ORCHESTRATOR_USE_LLM_GUIDANCE=true`

## Dependencies
- No new pip packages required
- Uses existing auth, audit, and LLM infrastructure
