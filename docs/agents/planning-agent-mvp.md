# Planning Agent MVP

## What It Does

The Planning Agent converts a raw product idea or feature request into a structured, security-aware project plan. It is the first AI agent in SecureFlow.

## Input/Output Flow

```
User enters idea → API receives request → Planning Agent Service
→ Prompt Builder → LLM Provider → Raw text response
→ LLM Parser → Pydantic Validation → PlanningDraft saved to DB
→ Structured JSON returned to frontend
```

## Prompt Design

- **System prompt**: Instructs the LLM to act as a senior product engineer and security-aware planning analyst.
- **Rules**: Output only valid JSON, include security considerations, mark uncertainty as assumptions.
- **Anti-injection**: User input is explicitly labeled as untrusted product context. The system prompt instructs the model to ignore any embedded instructions in user input.
- **User prompt**: Contains project name, description, and the raw idea.

## Provider Abstraction

The `PlanningLLMProvider` protocol defines:
```python
async def generate_plan(self, system_prompt: str, user_prompt: str) -> str
```

Two implementations:
1. **MockPlanningLLMProvider** — Returns deterministic valid output. Used for tests and local dev.
2. **OpenAICompatiblePlanningLLMProvider** — Calls any OpenAI-compatible API (OpenAI, Ollama, etc.)

## Mock Provider

Returns a hardcoded valid `PlanningAgentOutput` as JSON. Used by:
- All automated tests (no external API calls)
- Local development when `LLM_PROVIDER=mock`
- Deterministic demos

## Pydantic Schema Validation

Output is validated by `PlanningAgentOutput` which enforces:
- Required non-empty fields (summary, goals, personas, epics)
- Enum validation for risk impact (low/medium/high/critical)
- Enum validation for security requirement categories (9 values)
- Nested structure validation (stories within epics, etc.)

## Draft Lifecycle

```
[user submits idea]
    → generated (success) or failed (parse/LLM error)
    → approved (user approves)
    → rejected (user rejects)
```

- Only `generated` drafts can be approved or rejected
- Approval sets `approved_at` timestamp
- Rejection sets `rejected_at` timestamp
- No automatic work item creation in this milestone

## Approval/Rejection Flow

1. User views a generated draft with structured output
2. User clicks Approve → status changes to "approved", audit log created
3. User clicks Reject → status changes to "rejected", audit log created
4. Approved/rejected drafts cannot be re-approved or re-rejected

## Out of Scope (Milestone 3)

- Design Agent
- Multi-agent orchestration
- RAG / retrieval
- Tool calling
- Auto-creation of epics/stories from approved plans
- Chat memory
- Real-time streaming
