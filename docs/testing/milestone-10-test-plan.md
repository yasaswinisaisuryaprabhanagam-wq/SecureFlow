# Milestone 10 Test Plan — Deployment Readiness Agent

## Test Files

| File | Scope | Tests |
|------|-------|-------|
| `test_deployment_readiness_schema.py` | Pydantic schema validation | 11 |
| `test_deployment_readiness_parser.py` | LLM output parser | 7 |
| `test_deployment_readiness_readiness.py` | Deterministic readiness evaluator | 14 |
| `test_deployment_readiness_gate.py` | Deterministic deployment gate | 11 |
| `test_deployment_readiness_focus.py` | Deployment focus heuristic | 10 |
| `test_deployment_readiness_api.py` | API integration (generate/list/detail/approve/reject) | 19 |
| `test_deployment_readiness_security.py` | Cross-user isolation | 5 |

## Coverage

- Schema validation (valid/invalid/roundtrip)
- Parser (valid JSON, code fences, surrounding text, empty, invalid, missing fields)
- Readiness evaluator (all approved = ready, each blocker condition)
- Gate evaluator (blocker → blocked, high/medium required → changes_requested, human review → needs_human_review, clean → ready)
- Focus heuristic (backend, frontend, migration, config, requirements, env-specific risk)
- API: generate happy path, unapproved STP rejected, diff hash mismatch → failed, validation errors (422), 404, auth required, approve/reject lifecycle, audit logs
- Security: cross-user view/list/approve/reject/generate all blocked

## Mock Provider

All tests use `MockDeploymentReadinessLLMProvider`. No external LLM calls.
