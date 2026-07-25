# Development Readiness Gate

## Purpose

The Development Readiness Gate ensures all prerequisite artifacts are in a valid state before invoking the Development Agent LLM. This prevents wasted LLM calls and enforces the pipeline ordering.

## Evaluation Rules (Priority Order)

| Priority | Condition | Result |
|----------|-----------|--------|
| 1 | Planning draft missing or not approved | `blocked` |
| 2 | Design artifact missing or not approved | `blocked` |
| 3 | Security review missing or not approved | `blocked` |
| 4 | Security gate result is `fail` | `blocked` |
| 5 | Security gate result is `needs_human_review` | `needs_human_review` |
| 6 | Security gate result is `conditional_pass` | `conditional_ready` |
| 7 | Security gate result is `pass` | `ready` |

## Key Properties

- **Deterministic**: No LLM involvement in readiness evaluation
- **Fast**: Pure business logic checks on database fields
- **Strict**: Blocks generation if any prerequisite is invalid
- **Stored**: Result saved to `readiness_result` column on artifact

## Implementation

Located in `backend/app/development/readiness.py`:

```python
class DevelopmentReadiness(str, Enum):
    READY = "ready"
    CONDITIONAL_READY = "conditional_ready"
    BLOCKED = "blocked"
    NEEDS_HUMAN_REVIEW = "needs_human_review"

def evaluate_development_readiness(
    planning_approved: bool,
    design_approved: bool,
    review_approved: bool,
    security_gate_result: str | None,
) -> DevelopmentReadinessResult:
    ...
```

## Allows Generation

Only `ready` and `conditional_ready` allow plan generation to proceed:

```python
@property
def allows_generation(self) -> bool:
    return self.readiness in (
        DevelopmentReadiness.READY,
        DevelopmentReadiness.CONDITIONAL_READY,
    )
```

## Difference from LLM Readiness

The LLM output includes a `readiness_summary` field with `status` and `rationale`. This is stored for display purposes but **never used for gating**. The deterministic gate always takes precedence.
