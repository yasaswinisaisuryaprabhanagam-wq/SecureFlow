# Security Review Gate

## Purpose

The security gate is a deterministic function that evaluates the structured output of the Security Design Review Agent and produces a pass/fail/conditional result. This gate controls whether a security review can be approved for development to proceed.

## Gate Results

| Result | Meaning | Can Be Approved? |
|--------|---------|:----------------:|
| `pass` | No significant security concerns | ✅ Yes |
| `conditional_pass` | Medium-severity issues found; human review recommended | ✅ Yes (human override) |
| `fail` | Blocker or high-severity issues found | ❌ No |
| `needs_human_review` | Checklist items require human judgment | ✅ Yes |

## Evaluation Logic

The gate evaluates in priority order:

1. **Check findings for blocker/high severity** → `fail`
2. **Check findings for medium severity** → `conditional_pass`
3. **Check checklist for needs_human_review status** → `needs_human_review`
4. **Otherwise** → `pass`

Higher priority results override lower ones (e.g., a blocker finding overrides a needs_human_review checklist item).

## Implementation

```python
# backend/app/security_reviews/gate.py
from app.agents.security_review_schemas import SecurityReviewAgentOutput

def evaluate_security_gate(output: SecurityReviewAgentOutput) -> GateResult:
    ...
```

## Security Properties

- **Deterministic**: Same output always produces same gate result
- **Server-side only**: Gate is never computed or trusted from LLM output
- **Stored on model**: Result persisted as `gate_result` field on SecurityReviewArtifact
- **Enforced on approval**: HTTP 400 returned if attempting to approve a `fail` gate

## Test Coverage

See `backend/tests/test_security_review_gate.py` — 10 test cases covering:
- No findings → pass
- Low/info only → pass
- Medium → conditional_pass
- High/blocker → fail
- Checklist needs_human_review → needs_human_review
- Priority overrides (blocker > needs_human_review)
- Mixed severities
