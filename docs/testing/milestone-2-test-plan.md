# Milestone 2 – Test Plan

## Test Strategy

All backend API endpoints are tested via `pytest` with `httpx.AsyncClient`. Tests use an in-memory SQLite database to ensure isolation and speed.

## Test Infrastructure

- **Framework**: pytest + pytest-asyncio
- **HTTP Client**: httpx (AsyncClient with ASGITransport)
- **Database**: In-memory SQLite (per-test setup/teardown)
- **Fixtures**: `conftest.py` provides `client`, `create_user_and_token()`, `auth_header()`

## Test Suites

### Health Check (2 tests)
- `test_health_returns_200`
- `test_health_response_body`

### Authentication (14 tests)
- Signup: valid, duplicate email, short password, missing fields
- Login: valid, wrong password, non-existent email
- Me: valid token, no token, invalid token
- Edge cases: email normalization, long passwords, special characters

### Projects API (11 tests)
- CRUD: create, list, get, update, delete
- Authorization: cannot access other user's project (404)
- Validation: missing name, empty name
- Audit: create/update/delete generate entries

### Work Items API (10 tests)
- CRUD: create, list, get, update, delete
- Validation: parent must belong to same project
- Authorization: cannot access other user's work items
- Types/status: type enum validation, status transitions

### Acceptance Criteria API (6 tests)
- Create, list, update (text + completion), delete
- Authorization: cannot access criteria on other user's items

### Security Requirements API (7 tests)
- Create with category, list, update, delete
- Category enum validation
- Authorization: cross-user access denied

### Audit Log API (7 tests)
- List entries for project
- Entries sorted newest first
- Entries created on work item CRUD
- Authorization: cannot view other user's audit
- Empty log for new project

## Running Tests

```bash
cd backend
.\.venv\Scripts\Activate.ps1
pytest -v
```

## Expected Results

- **Total tests**: 57
- **Expected**: All passing
- **Coverage**: All API endpoints, authorization boundaries, validation rules

## Frontend Verification

- Build verification: `npm run build` completes without errors
- Manual testing: Login → Dashboard → Projects → Create/View/Delete
- Accessibility: All form inputs have visible labels and proper `id`/`htmlFor` associations

## Acceptance Criteria Coverage

| # | Criterion | Test Coverage |
|---|-----------|--------------|
| 1 | Project CRUD endpoints | test_projects_api.py |
| 2 | Projects scoped to owner | test_projects_api::test_cannot_access_other_users_project |
| 3 | Work item CRUD | test_work_items_api.py |
| 4 | Work item types (epic/story/task) | test_work_items_api::test_create_work_item |
| 5 | Status workflow | test_work_items_api::test_update_work_item_status |
| 6 | Parent-child within project | test_work_items_api::test_parent_must_be_same_project |
| 7 | AC CRUD | test_acceptance_criteria_api.py |
| 8 | SR with categories | test_security_requirements_api.py |
| 9 | Audit log on mutations | test_audit_api.py |
| 10 | Audit read-only by owner | test_audit_api::test_cannot_access_other_users_audit |
| 11 | Input validation | Multiple tests with invalid data |
| 12 | Auth on all endpoints | All suites test unauthorized access |
| 13-18 | Frontend features | Manual + build verification |
| 19 | Accessible forms | Code review (labels with htmlFor) |
| 20 | Backend tests pass | pytest run |
| 21 | Frontend build passes | npm run build |
| 22 | Documentation | This file + security docs |
| 23 | No secrets committed | Code review |
