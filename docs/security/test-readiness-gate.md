# Test Readiness Gate — Deterministic Evaluation

## Purpose

The readiness gate ensures test plans are only generated from valid, approved artifact chains. Unlike the LLM output, this evaluation is **deterministic** and runs before the LLM call.

## Evaluation Rules (priority order)

| # | Check | Result if Failed |
|---|-------|-----------------|
| 1 | Code review status == "approved" | **blocked** |
| 2 | Code review gate_result == "pass" | **blocked** |
| 3 | Submitted diff_hash == code_review.diff_hash | **blocked** |
| 4 | Development plan status == "approved" | **blocked** |
| 5 | Planning draft status == "approved" | **conditional_ready** (warning) |
| 6 | Design artifact status == "approved" | **conditional_ready** (warning) |
| 7 | Security review status == "approved" | **conditional_ready** (warning) |
| 8 | All checks pass | **ready_for_test_authoring** |

## Readiness Statuses

| Status | Can Generate? | Can Approve? |
|--------|:------------:|:------------:|
| `ready_for_test_authoring` | ✅ | ✅ |
| `conditional_ready` | ✅ | ✅ |
| `blocked` | ❌ (stored as failed) | ❌ |
| `needs_human_review` | ✅ | ❌ |

## Implementation

Located at: `backend/app/test_plans/readiness.py`

```python
def evaluate_test_readiness(
    code_review_status: str,
    code_review_gate_result: str | None,
    code_review_diff_hash: str | None,
    submitted_diff_hash: str,
    dev_plan_status: str,
    planning_draft_status: str | None,
    design_artifact_status: str | None,
    security_review_status: str | None,
) -> ReadinessResult:
```

## Diff Hash Verification

The diff hash check prevents "bait and switch" attacks where:
1. User submits diff A for code review → review passes
2. User submits diff B for test plan generation → different code

By requiring `sha256(submitted_diff) == code_review.diff_hash`, we ensure the test plan is generated for the exact same diff that was reviewed and approved.
