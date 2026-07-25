# Milestone 3 — Test Plan

## Test Strategy

All backend tests use `MockPlanningLLMProvider`. No real external LLM is called. Tests verify schema validation, output parsing, API behavior, authorization, and audit logging.

## Test Suites

### Schema Tests (`test_planning_agent_schema.py`) — 14 tests

1. Valid planning output passes validation
2. Missing summary fails
3. Empty summary fails
4. Missing goals fails
5. Empty goals list fails
6. Missing epics fails
7. Empty epics list fails
8. Missing personas fails
9. Invalid risk impact fails
10. Invalid security requirement category fails
11. Empty risk text fails
12. Empty persona name fails
13. All valid risk impacts accepted
14. All valid security categories accepted

### Parser Tests (`test_planning_agent_parser.py`) — 9 tests

1. Parses clean JSON
2. Parses JSON in code fences
3. Parses fenced JSON without language tag
4. Parses JSON with surrounding text
5. Rejects empty input
6. Rejects whitespace only
7. Rejects invalid JSON
8. Rejects schema-invalid JSON
9. Rejects JSON with wrong schema

### API Tests (`test_planning_drafts_api.py`) — 13 tests

1. Generate planning draft for own project
2. Generated draft does not expose API key
3. List planning drafts
4. Get planning draft by ID
5. Approve generated draft
6. Reject generated draft
7. Cannot approve already-approved draft
8. Cannot reject already-rejected draft
9. Invalid idea (too short) rejected
10. Empty title rejected
11. Audit log created on generation
12. Audit log created on approval
13. Audit log created on rejection

### Security Tests (`test_planning_drafts_security.py`) — 10 tests

1. Unauthenticated cannot generate
2. Unauthenticated cannot list
3. Unauthenticated cannot view draft
4. User2 cannot generate for User1's project
5. User2 cannot list User1's drafts
6. User2 cannot view User1's draft
7. User2 cannot approve User1's draft
8. User2 cannot reject User1's draft
9. Client cannot set owner_id
10. Prompt injection does not override behavior

## Running Tests

```bash
cd backend
.\.venv\Scripts\Activate.ps1
pytest tests/test_planning_agent_schema.py tests/test_planning_agent_parser.py tests/test_planning_drafts_api.py tests/test_planning_drafts_security.py -v
```

## Frontend Verification

```bash
cd frontend
npm run build
```

## Manual Smoke Test

1. Log in
2. Create or open a project
3. Click "Planning Agent" link
4. Enter a plan title and feature idea
5. Click "Generate Plan"
6. View structured output (summary, goals, epics, security considerations)
7. Click "Approve" on the generated draft
8. Verify status changes to "approved"
9. Generate another draft and reject it
10. Verify audit log shows generation, approval, and rejection entries
11. Log in as a different user and verify you cannot access the other user's planning drafts
