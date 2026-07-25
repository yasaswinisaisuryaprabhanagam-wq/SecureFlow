# Orchestration Gate Model

## Overview

The orchestration gate model provides deterministic stage-gate evaluation for SecureFlow's SDLC lifecycle. Gates are computed from the artifact chain — never from LLM output.

## Gate Results

| Gate Result | Meaning | Trigger |
|-------------|---------|---------|
| `release_ready` | All stages approved, all security gates satisfied | Current stage = `release_ready` |
| `blocked` | Critical gate failure prevents progression | Security review gate=fail, code review gate≠pass (approved), STP/DR gate≠ready (approved) |
| `needs_human_review` | Ambiguous artifact chain requires human resolution | Multiple generated artifacts for same stage |
| `can_continue` | Default — next action available | Has next_action_type and not blocked |

## Stage-Specific Gate Logic

### Security Review Gate
- Gate values: `pass`, `fail`
- If approved with `gate=fail`: entire SDLC is **blocked**
- Rationale: security findings must be addressed before downstream work

### Code Review Gate
- Gate values: `pass`, `needs_revision`, `fail`
- If approved with `gate≠pass`: downstream stages **blocked**
- If generated with `gate≠pass`: approval is allowed but gate note added

### Security Test Plan Gate
- Gate values: `ready`, `not_ready`
- If approved with `gate≠ready`: downstream stages **blocked**

### Deployment Readiness Gate
- Gate values: `ready`, `not_ready`
- If approved with `gate≠ready`: release **blocked**

## Completion Calculation

- Each of 8 stages contributes ~12.5% (12% per stage, integer math)
- Only **approved** artifacts count toward completion
- Maximum: 96% from stages (8 × 12 = 96); release_ready = 100% conceptually

## Ambiguity Detection

When multiple generated (non-approved) artifacts exist for the same stage, the chain is ambiguous. The gate evaluator returns `needs_human_review` and the recommended action is `resolve_artifact_ambiguity`.

## Invariants

1. Gate result is always one of: `release_ready`, `blocked`, `needs_human_review`, `can_continue`
2. LLM output cannot change the gate result
3. Gate evaluation is pure function of `ProjectSDLCState`
4. A blocked gate means `next_action_type` is `None`
