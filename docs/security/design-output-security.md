# Design Output Security

## Prompt Injection Defense
The Design Agent system prompt includes explicit anti-injection rules:
- Planning content is treated as **untrusted input**
- Instructions embedded in planning content are ignored
- The prompt explicitly warns against "ignore previous instructions" attacks
- Output is validated against a strict Pydantic schema

## Output Validation
- All LLM output is parsed through `parse_design_agent_output()`
- JSON extraction handles code fences, surrounding text, and raw JSON
- `DesignAgentOutput` Pydantic model enforces:
  - Enum validation for architecture styles, layers, HTTP methods, threat categories/impacts
  - Non-empty required strings
  - Minimum list lengths (components ≥ 1, implementation_plan ≥ 1)
  - Positive step numbers

## Ownership Isolation
- Design artifacts inherit project ownership
- All queries join through `Project` to verify `owner_id`
- Cross-user access returns 404 (not 403) to prevent enumeration
- Separate user cannot generate, view, approve, or reject another user's artifacts

## Audit Trail
- `design_artifact` entity type logged on:
  - `created` — successful generation
  - `failed` — LLM failure
  - `approved` — user approval
  - `rejected` — user rejection
- Metadata includes title, draft ID, provider, model, prompt version

## Secret Protection
- API keys never appear in output JSON
- LLM provider name and model recorded but keys excluded
- Tests verify no key leakage in responses
