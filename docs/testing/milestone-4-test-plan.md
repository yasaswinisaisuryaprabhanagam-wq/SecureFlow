# Milestone 4 Test Plan — Design Handoff Agent

## Test Files

### 1. `test_design_agent_schema.py` (14 tests)
Schema validation tests for `DesignAgentOutput`:
- Minimal valid output parses correctly
- Empty summary rejected
- Empty components list rejected
- Empty implementation plan rejected
- Invalid architecture style rejected
- Invalid component layer rejected
- Invalid HTTP method rejected
- Invalid threat category rejected
- Invalid threat impact rejected
- Negative/zero step number rejected
- All valid architecture styles accepted
- All valid component layers accepted
- Full output with all sections
- Sensitive entity field detection

### 2. `test_design_agent_parser.py` (9 tests)
Parser tests for `parse_design_agent_output()`:
- Valid JSON parses successfully
- JSON in code fences extracted
- JSON with surrounding text extracted
- Empty string raises error
- Whitespace-only raises error
- Invalid JSON raises error
- Valid JSON but wrong schema raises error
- Missing required field raises error
- Extra fields accepted (forward compatibility)

### 3. `test_design_artifacts_api.py` (14 tests)
API endpoint tests:
- Generate from approved draft (201, output present)
- Generate from unapproved draft (400)
- Generate from nonexistent draft (404)
- Generate without title (422)
- Generate without auth (401/403)
- List artifacts for project (200)
- List for nonexistent project (404)
- Get artifact detail (200)
- Get nonexistent artifact (404)
- Approve artifact (200, status=approved)
- Approve already approved (400)
- Reject artifact (200, status=rejected)
- No API key in output
- LLM failure creates failed artifact (monkeypatch)

### 4. `test_design_artifacts_security.py` (10 tests)
Security/ownership isolation:
- User B cannot view User A's artifact
- User B cannot list User A's artifacts
- User B cannot approve User A's artifact
- User B cannot reject User A's artifact
- User B cannot generate from User A's draft
- All endpoints return 401/403 without auth
- Approve creates audit log
- Reject creates audit log
- Generate creates audit log

## Total: 47 new M4 tests
## Grand total: 150 tests (104 M0-M3 + 46 M4)
