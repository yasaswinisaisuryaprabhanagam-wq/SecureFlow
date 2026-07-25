# Milestone 7 — Test Plan

## Test Suites

| File | Tests | Coverage Area |
|------|-------|---------------|
| `test_code_review_agent_schema.py` | 16 | Pydantic schema validation, enum values, round-trip serialization |
| `test_code_review_agent_parser.py` | 8 | JSON extraction, parse error handling, malformed input |
| `test_code_review_diff_parser.py` | 14 | Unified diff parsing, hunk extraction, size limits, error cases |
| `test_code_review_diff_safety.py` | 10 | Pattern detection for all 7 sensitive patterns, false positive avoidance |
| `test_code_review_gate.py` | 11 | Gate logic for all severity/checklist combinations |
| `test_code_reviews_api.py` | 24 | Full API integration: generate, list, get, approve, reject, error cases |
| `test_code_reviews_security.py` | 6 | Auth enforcement, ownership validation, cross-user isolation |

**Total: 89 tests** (354 total suite including M0–M6)

## Key Test Scenarios

### Schema Tests
- All enum values validate correctly
- Required fields enforced
- Optional fields default properly
- Full output round-trip serialization

### Parser Tests
- Valid JSON in fenced code blocks
- JSON without fences
- Malformed JSON raises `CodeReviewParseError`
- Missing required fields raise error

### Diff Parser Tests
- Single-file and multi-file diffs
- Binary file detection
- Empty diff rejection
- Non-unified format rejection
- Oversized diff rejection
- Line count computation

### Diff Safety Tests
- Each pattern detected when in added lines
- Patterns in removed lines ignored
- Patterns in context lines ignored
- Multiple findings returned
- Clean diff passes

### Gate Tests
- Blocker → blocked
- Major → changes_requested
- Gap in checklist → changes_requested
- Needs human review in checklist → needs_human_review
- No issues → pass
- Max severity correctly computed

### API Integration Tests
- Full generate flow with mock provider
- Approve only when gate=pass
- Reject any generated review
- Cannot approve already-rejected
- Safety precheck blocks generation
- List excludes diff text
- Get includes full output

### Security Tests
- Unauthenticated requests return 401
- Other user's reviews return 404
- Ownership enforced on approve/reject
