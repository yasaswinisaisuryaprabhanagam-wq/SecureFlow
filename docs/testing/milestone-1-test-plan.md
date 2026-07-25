# SecureFlow — Milestone 1 Auth Test Plan

## Test Suite

File: `backend/tests/test_auth.py` (14 tests)
File: `backend/tests/test_health.py` (2 tests from Milestone 0)

## Test Matrix

### Signup Tests

| # | Test | Input | Expected | Status |
|---|------|-------|----------|--------|
| 1 | `test_signup_success` | Valid email, password, name | 201, user profile returned, no password hash | PASS |
| 2 | `test_signup_duplicate_email` | Same email twice | 409 Conflict | PASS |
| 3 | `test_signup_email_normalized_lowercase` | Mixed-case email | Stored as lowercase | PASS |
| 4 | `test_signup_short_password_rejected` | Password < 8 chars | 422 Validation Error | PASS |
| 5 | `test_signup_invalid_email_rejected` | "not-an-email" | 422 Validation Error | PASS |
| 6 | `test_signup_missing_fields_rejected` | Empty body | 422 Validation Error | PASS |

### Login Tests

| # | Test | Input | Expected | Status |
|---|------|-------|----------|--------|
| 7 | `test_login_success` | Correct credentials | 200, access_token + bearer type | PASS |
| 8 | `test_login_wrong_password` | Wrong password | 401, generic error message | PASS |
| 9 | `test_login_nonexistent_user` | Unknown email | 401, same generic message | PASS |
| 10 | `test_login_case_insensitive_email` | Mixed-case email | 200, token returned | PASS |

### Protected Endpoint Tests

| # | Test | Input | Expected | Status |
|---|------|-------|----------|--------|
| 11 | `test_me_with_valid_token` | Valid Bearer token | 200, user profile | PASS |
| 12 | `test_me_without_token` | No Authorization header | 403 Forbidden | PASS |
| 13 | `test_me_with_invalid_token` | Garbage token string | 401 Unauthorized | PASS |
| 14 | `test_me_with_expired_token` | Expired JWT | 401 Unauthorized | PASS |

### Health Tests (Milestone 0)

| # | Test | Input | Expected | Status |
|---|------|-------|----------|--------|
| 15 | `test_health_returns_ok` | GET /health | 200, status ok | PASS |
| 16 | `test_health_response_has_required_fields` | GET /health | status, service, version present | PASS |

## Security Coverage

- [x] Password hash never returned in API responses
- [x] Invalid credentials return generic message (no user enumeration)
- [x] Missing token → rejected
- [x] Invalid token → rejected
- [x] Expired token → rejected
- [x] Duplicate email → rejected
- [x] Short password → rejected
- [x] Invalid email format → rejected

## Run Command

```bash
cd backend
pytest -v
```
