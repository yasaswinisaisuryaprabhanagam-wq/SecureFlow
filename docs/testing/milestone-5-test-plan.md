# Milestone 5 Test Plan

## Overview

Milestone 5 adds the Security Design Review Agent with comprehensive test coverage across 5 test files (56 new tests, 206 total).

## Test Files

### 1. `test_security_review_agent_schema.py` (12 tests)

Schema validation for `SecurityReviewAgentOutput`:
- ✅ Minimal valid output accepted
- ✅ Empty summary rejected
- ✅ Invalid finding category rejected
- ✅ Invalid finding severity rejected
- ✅ Invalid checklist status rejected
- ✅ Invalid overall risk rejected
- ✅ Empty required strings in findings rejected
- ✅ All valid severities accepted (blocker/high/medium/low/info)
- ✅ All valid categories accepted (13 categories)
- ✅ All checklist statuses accepted
- ✅ All overall risk levels accepted
- ✅ Full output with findings and actions

### 2. `test_security_review_agent_parser.py` (9 tests)

Output parsing from raw LLM text:
- ✅ Valid JSON parsed
- ✅ JSON in code fences parsed
- ✅ JSON with surrounding text parsed
- ✅ Empty string raises SecurityReviewParseError
- ✅ Whitespace-only raises SecurityReviewParseError
- ✅ Invalid JSON raises SecurityReviewParseError
- ✅ Valid JSON / wrong schema raises SecurityReviewParseError
- ✅ Missing required field raises SecurityReviewParseError
- ✅ Extra fields accepted (forward-compatible)

### 3. `test_security_review_gate.py` (10 tests)

Deterministic gate evaluation:
- ✅ No findings → pass
- ✅ Low finding → pass
- ✅ Info finding → pass
- ✅ Medium finding → conditional_pass
- ✅ High finding → fail
- ✅ Blocker finding → fail
- ✅ Checklist needs_human_review → needs_human_review
- ✅ Blocker overrides needs_human_review
- ✅ High overrides needs_human_review
- ✅ Mixed low+medium → conditional_pass

### 4. `test_security_reviews_api.py` (17 tests)

API endpoint integration:
- ✅ Generate security review (full output verified)
- ✅ Gate result stored deterministically
- ✅ Unapproved design artifact fails (400)
- ✅ Nonexistent artifact fails (404)
- ✅ Empty title fails (422)
- ✅ No auth fails (401/403)
- ✅ List security reviews
- ✅ Get security review
- ✅ Approve review
- ✅ Cannot approve fail gate (400)
- ✅ Double approve fails (400)
- ✅ Reject review
- ✅ No API key in response
- ✅ Bad provider → failed status with error_message
- ✅ Audit log on generation
- ✅ Audit log on approval
- ✅ Audit log on rejection

### 5. `test_security_reviews_security.py` (8 tests)

Ownership isolation and authorization:
- ✅ User B cannot view User A's review
- ✅ User B cannot list User A's reviews
- ✅ User B cannot approve User A's review
- ✅ User B cannot reject User A's review
- ✅ User B cannot generate from User A's design
- ✅ Unauthenticated access blocked on all endpoints
- ✅ Client cannot set owner_id/output_json/gate_result
- ✅ Approval/rejection only from generated status

## Running Tests

```bash
cd backend
.\.venv\Scripts\Activate.ps1
python -m pytest tests/ -v --tb=short
```

## Coverage Areas

| Area | Coverage |
|------|----------|
| Schema validation | Pydantic model + all enum values |
| Parser | JSON extraction, error handling |
| Gate logic | All severity/checklist combinations |
| API CRUD | Generate, list, get, approve, reject |
| Authorization | Ownership isolation, unauthenticated |
| Audit | All state transitions logged |
| Error handling | LLM failure, invalid input |
