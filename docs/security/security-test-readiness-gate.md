# Security Test Readiness Gate

## Purpose

Evaluates whether the SDLC artifact chain is complete and consistent before allowing Security Test Plan generation.

## Statuses

| Status | Description | Allows Generation |
|--------|-------------|-------------------|
| `ready_for_security_test_authoring` | All artifacts approved, hashes match | Yes |
| `conditional_ready` | Minor gaps but generation allowed | Yes |
| `blocked` | Missing approvals or hash mismatches | No |
| `needs_human_review` | Ambiguous state requiring human decision | No |

## Checks Performed

1. **Planning Draft**: Must exist and be approved
2. **Design Artifact**: Must exist and be approved
3. **Security Review**: Must exist and be approved
4. **Development Plan**: Must exist and be approved
5. **Code Review**: Must be approved AND gate result must be "pass"
6. **Test Plan**: Must be approved
7. **Test Plan diff_hash**: Must match code review's diff_hash
8. **Code Review diff_hash**: Must match the submitted diff

## Blocking Conditions

- Any artifact in unapproved state → `blocked`
- Code review gate not "pass" → `blocked`
- Diff hash mismatch → `blocked`
- Multiple blockers reported in result

## Diff Hash Matching

The readiness evaluator checks two diff hash comparisons:

1. **Submitted diff hash vs. Test Plan diff hash**: Ensures the diff being planned for security testing is the same diff that was used in the approved test plan.
2. **Submitted diff hash vs. Code Review diff hash**: Ensures the diff is the same one that was code-reviewed and passed the gate.

Both comparisons must pass. A mismatch on either blocks generation before the LLM is called, preventing stale or inconsistent security test plans.
