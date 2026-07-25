# Milestone 8 — Test Agent MVP

## Summary

The Test Agent MVP generates structured Test Plan Artifacts that describe **what to test** and **how to structure tests** — without writing, modifying, or executing any test code.

## Inputs

- An approved Code Review with `gate_result == "pass"`
- The same unified diff that was reviewed (hash must match)
- All upstream approved artifacts (planning, design, security review, development plan)

## Outputs

A Test Plan Artifact containing:
- Test readiness assessment
- Scope definition (in/out of scope)
- Coverage focus areas (from diff analysis)
- Structured test suites with individual test cases
- Authorization test plan
- Negative test plan
- Audit test plan
- Frontend test plan
- Suggested test file paths
- Recommended CLI commands
- Traceability matrix (acceptance criteria ↔ test cases)
- Required-before-validation items
- Manual smoke tests
- Human review notes and open questions

## Workflow

1. User selects an approved code review (gate=pass) from the dropdown
2. User pastes the same unified diff that was reviewed
3. System verifies readiness deterministically
4. If ready → calls Test Agent LLM to generate plan
5. User reviews the structured test plan
6. User approves or rejects the plan

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/code-reviews/{id}/test-plans/generate` | Generate test plan |
| GET | `/api/projects/{id}/test-plans` | List project test plans |
| GET | `/api/test-plans/{id}` | Get test plan detail |
| POST | `/api/test-plans/{id}/approve` | Approve test plan |
| POST | `/api/test-plans/{id}/reject` | Reject test plan |

## Limitations

- Does NOT write test code
- Does NOT execute tests
- Does NOT create files on disk
- Output is a planning artifact only
- Mock provider used in development (not a real LLM)
- Human review recommended for production use
