# Security Test Agent — Security Design

## Threat Model

### Authentication & Authorization
- All endpoints require valid JWT token
- Project ownership enforced via `owner_id` on all queries
- Cross-user isolation: users cannot view/modify other users' security test plans

### Input Validation
- Title: 1–300 characters (Pydantic min_length/max_length)
- Diff text: 1–60,000 characters
- IDs validated as UUID format in path parameters

### LLM Output Safety
- JSON output parsed with strict Pydantic validation
- No raw LLM output rendered to users without sanitization
- Anti-prompt-injection warning in system prompt
- No command execution from LLM suggestions

### Data Protection
- Security test plans stored with owner_id for isolation
- No sensitive data in LLM prompts beyond code diffs
- Audit logs capture all generate/approve/reject actions

### Rate Limiting
- Inherits application-wide rate limiting middleware

## Security Controls

1. **Ownership enforcement**: All queries filter by `owner_id`
2. **Gate evaluation**: Automatic gate assessment prevents approval of flawed plans
3. **Readiness check**: Validates full chain approval before generation
4. **Diff hash verification**: SHA-256 hash of submitted diff must match both Test Plan and Code Review diff hashes; mismatch blocks generation before LLM call
5. **Audit trail**: All mutations logged with entity_type="security_test_plan"

## MVP Scope Boundaries

The Security Test Agent MVP does NOT:
- Write, create, or modify test files
- Execute security tests or any test code
- Run SAST, DAST, or dependency scanners
- Claim scanner results or coverage measurements
- Create files, branches, commits, PRs, or work items from output
- Execute recommended commands

All suggested files and commands in the output are informational suggestions only.
