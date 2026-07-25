# Human Approval Model

## Core Principle

Every agent execution in SecureFlow requires explicit human approval. This document explains why the approval model separates proposal, approval, and execution into distinct steps.

## Proposed vs Approved vs Executed

| State | Meaning | What Can Happen |
|-------|---------|----------------|
| Proposed | Request created, may need inputs | User provides inputs, cancels, or rejects |
| Approved | Human reviewed and approved | User can trigger execution |
| Executed | Specialist agent ran successfully | Generated artifact needs its own approval |

## Why Approval Does Not Execute

Separating approval from execution provides:
1. **Time to review** — User can approve but execute later
2. **State revalidation** — Execution re-checks SDLC state, catching changes since approval
3. **Runtime input collection** — Diff-based actions require runtime input at execution time
4. **Audit trail clarity** — Distinct audit events for approval and execution

## Why Execution Does Not Approve Generated Artifacts

Generated specialist artifacts (planning drafts, designs, reviews, etc.) are LLM outputs that must be human-reviewed before they affect downstream stages. Executing a request generates the artifact with status "generated" — the user must separately approve or reject it through the specialist page.

## Why Separate Approve and Execute Steps Are Safer

```
Request → [Human Reviews] → Approve → [Time Passes] → Execute
                                        ↓
                              Re-check SDLC state
                              Validate staleness
                              Collect runtime inputs
                              Call specialist service
```

If state changed between approval and execution, the request is marked stale and execution is blocked. This prevents acting on outdated assumptions.

## Stale Request Handling

A request becomes stale when the SDLC state no longer supports the requested action. Stale requests:
- Cannot be approved
- Cannot be executed
- Are preserved with a safe reason for audit purposes
- Are never auto-deleted

## Audit Requirements

Every transition creates an audit entry:
- Proposal, input update, approval, rejection, execution, failure, cancellation, staleness
- No secrets, diffs, API keys, or stack traces in audit metadata
