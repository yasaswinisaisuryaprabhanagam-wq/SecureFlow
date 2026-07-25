# Code Review Gate

## Purpose

The code review gate provides a deterministic, server-side quality gate that summarizes the LLM's findings into an actionable decision. The gate result is **never sourced from the LLM** — it is computed from the structured output.

## Gate Results

| Result | Meaning | Can Approve? |
|--------|---------|-------------|
| `pass` | No blocking issues found | ✅ Yes |
| `changes_requested` | Issues requiring fixes before merge | ❌ No |
| `blocked` | Critical issues or safety precheck failure | ❌ No |
| `needs_human_review` | Requires human judgment | ❌ No |

## Evaluation Rules (Priority Order)

1. **Any finding with severity `blocker`** → `blocked`
2. **Any finding with severity `major`** → `changes_requested`
3. **Any checklist item with status `gap`** → `changes_requested`
4. **Any checklist item with status `needs_human_review`** → `needs_human_review`
5. **Otherwise** → `pass`

## Max Severity Calculation

Computed from all findings using severity hierarchy:
`blocker > major > minor > quick_win > observation > none`

## Approval Enforcement

- Only artifacts with `gate_result == "pass"` can be approved via the API
- Reject is allowed for any `status == "generated"` artifact
- Already approved/rejected artifacts cannot be changed

## Implementation

- Module: `backend/app/code_reviews/gate.py`
- Function: `evaluate_code_review_gate(output) → CodeReviewGateResult`
- Enums: `CodeReviewGate`, `MaxSeverity`
