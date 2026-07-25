# Security Test Plan Gate

## Purpose

Evaluates the generated Security Test Plan output quality to determine if it can be approved.

## Statuses

| Status | Description | Allows Approval |
|--------|-------------|-----------------|
| `ready` | No blocking gaps | Yes |
| `changes_requested` | Medium/high gaps found | No |
| `blocked` | Critical/blocker gaps | No |
| `needs_human_review` | Human review dependency noted | No |

## Evaluation Logic

1. Scan all `gap_findings` in the agent output
2. Classify by severity:
   - `blocker` → immediate `blocked` status
   - `high` or `medium` (when `requires_resolution=true`) → `changes_requested`
   - `low` or `info` → acceptable, no impact
3. If `human_review_notes` present and no blockers → `needs_human_review`
4. Blocker severity overrides human_review status

## Approval Prerequisites

A security test plan can only be approved when:
- Status is `"generated"`
- Readiness result is `ready_for_security_test_authoring` or `conditional_ready`
- Plan gate result is `"ready"`
