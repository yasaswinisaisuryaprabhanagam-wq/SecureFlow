# Agent Execution Security Model

## Trust Model

1. **Deterministic Orchestrator state is source of truth** — LLM guidance cannot approve or trigger execution.
2. **Human approval is mandatory** — No request can execute without explicit human approval.
3. **Execution revalidates current state** — Stale requests are blocked at execution time.
4. **No automatic specialist-agent execution** — Every execution requires a human trigger.
5. **Stale requests cannot execute** — State changes invalidate pending requests.

## Access Control

- All endpoints require JWT authentication
- All queries filter by project ownership (`Project.owner_id == current_user.id`)
- Execution requests join through Project table for ownership verification
- Cross-user access returns 404 (not 403) to prevent information leakage

## What Cannot Happen

- LLM output cannot approve execution
- Client cannot set `owner_id`, `status`, `result_artifact_id`, or execution timestamps
- Execution cannot run unsupported actions (only `generate_*` actions)
- Raw diff text is not stored by default
- API keys and secrets are never in API responses or audit logs
- Raw stack traces are never exposed
- Generated artifacts are not auto-approved
- No commands, tests, scanners, or deployments run
- No branches, commits, PRs, releases, or infrastructure files are created

## Audit Trail

Every state transition creates an audit log entry:
- `created` — Request proposed
- `updated` — Inputs updated  
- `approved` — Request approved
- `rejected` — Request rejected
- `executing` — Execution started
- `executed` — Execution completed
- `failed` — Execution failed
- `cancelled` — Request cancelled
- `stale` — Request marked stale

Audit metadata excludes: raw diffs, API keys, secrets, stack traces, full upstream artifact outputs.

## Prompt Injection Considerations

The execution workflow does not directly process LLM output for execution decisions. The Orchestrator's deterministic state (computed from the artifact chain) determines what actions are valid. LLM guidance is advisory only and cannot influence execution flow.

User-supplied inputs (title, idea, diff) are passed to specialist agent services which have their own input validation and prompt injection defenses.
