# Milestone 12 — Human-in-the-Loop Agent Execution Workflow MVP

## Summary

Milestone 12 adds a controlled execution workflow that allows users to request, approve, and execute specialist agent actions through explicit human steps. The Orchestrator proposes the next valid action; a human must approve before execution.

## Key Deliverables

### Backend
- `AgentExecutionRequest` model with full lifecycle tracking
- Proposal builder using deterministic Orchestrator state
- Input requirements for all 8 executable actions
- Validation for approval, execution, rejection, and cancellation
- Stale request detection
- Execution dispatcher mapping to existing specialist services
- 8 REST API endpoints with JWT auth and ownership isolation
- Audit logging for all state transitions

### Frontend
- AgentExecutionPage with next action card, request form, input form, approval panel, execution panel
- Request list with status badges and result links
- Runtime diff input for diff-based actions
- Navigation to specialist pages for non-executable actions

### Tests
- 81 new tests across 7 files
- Proposal, input requirements, validation, stale check, executor, API, security

### Documentation
- Human-in-the-loop execution MVP spec
- Agent execution security model
- Human approval model
- Milestone 12 product doc
- Test plan
- Agent definition file

## Configuration
- `AGENT_EXECUTION_STORE_RAW_DIFF=false`
- `AGENT_EXECUTION_MAX_INPUT_CHARS=60000`
- `AGENT_EXECUTION_ALLOW_AUTORUN=false`
