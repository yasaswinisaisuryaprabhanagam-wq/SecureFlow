# Human-in-the-Loop Agent Execution — MVP

## What It Is

Human-in-the-Loop Agent Execution is a controlled workflow that allows authenticated users to request, approve, and execute specialist agent actions through an explicit multi-step process.

Unlike full autonomy, every execution requires:
1. A human to create an execution request
2. A human to provide required inputs
3. A human to explicitly approve the request
4. A human to explicitly trigger execution
5. The system to revalidate state before executing

## How It Differs from Full Autonomy

| Aspect | Full Autonomy | Human-in-the-Loop |
|--------|--------------|-------------------|
| Execution trigger | Automatic | Human click |
| Approval | Automatic | Human decision |
| State validation | Once | Before every transition |
| Stale handling | N/A | Blocks execution |
| Generated artifact approval | Automatic | Separate human step |

## Execution Request Lifecycle

```
proposed → inputs_required → ready_for_approval → approved → executing → executed
                                                  → rejected
                                                  → cancelled
                                                  → stale
```

### Proposal Phase
The Orchestrator determines the next valid action. If it's a `generate_*` action, the user can create an execution request. Non-executable actions (approve/reject) show navigation guidance instead.

### Input Phase
Required stored inputs (title, idea, environment) must be provided. Sensitive runtime inputs (diff_text) are NOT stored and must be supplied at execution time.

### Approval Phase
The user reviews prerequisites, inputs, and security notes, then approves or rejects. Approval re-checks the current SDLC state. If the request is stale, approval is blocked.

### Execution Phase
The user triggers execution on an approved request. The system:
1. Re-validates ownership and SDLC state
2. Checks for staleness
3. Validates all inputs including runtime inputs
4. Calls the existing specialist agent service
5. Links the generated artifact to the request
6. Does NOT approve the generated artifact

### Stale Request Handling
A request becomes stale when:
- The project's next action no longer matches the request
- The project entered blocked or needs_human_review state
- Required upstream artifacts changed

Stale requests cannot be approved or executed.

### Result Artifact Linking
After successful execution, the request stores:
- `result_artifact_type` (e.g., "planning_draft")
- `result_artifact_id` (the generated artifact's ID)
- `result_summary_json` (artifact metadata)

The generated artifact still requires its own human approval through the specialist page.

## Out of Scope

- Full autonomous orchestration
- Automatic specialist-agent execution
- Automatic artifact approval/rejection
- Command/test/scanner/deployment execution
- Branch/commit/PR/release creation
- External integrations
