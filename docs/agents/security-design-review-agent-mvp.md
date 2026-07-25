# Security Design Review Agent — MVP Specification

## Overview

The Security Design Review Agent is the third AI agent in the SecureFlow pipeline. It performs an automated security review of **approved design artifacts** before any development begins. The agent produces structured, deterministic security assessments that gate the development process.

## Pipeline Position

```
Planning Agent → Design Handoff Agent → **Security Design Review Agent** → [Development Agent - future]
```

## Input Requirements

- **Design Artifact**: Must have `status = "approved"` (enforced server-side)
- **Project Context**: Project name & description
- **Planning Context**: Planning draft output (if linked)
- **Design Context**: Full design artifact output JSON

## Output Structure

The agent produces a `SecurityReviewAgentOutput` with:

1. **Summary** — High-level review summary
2. **Review Scope** — What contexts were reviewed (project, planning, design)
3. **Risk Assessment** — Overall risk level (low/medium/high/critical) with rationale
4. **Findings** — Individual security findings with:
   - Unique ID (SEC-XXX)
   - Category (authentication, authorization, input_validation, etc.)
   - Severity (blocker, high, medium, low, info)
   - Affected area, evidence, risk description, recommendation
5. **Security Checklist** — 10-category pass/gap/not_applicable/needs_human_review
6. **Required Before Development** — Blocking action items mapped to findings
7. **Recommended Before Deployment** — Non-blocking recommendations
8. **Security Test Plan** — Categorized tests (unit, integration, auth, negative, audit, manual)
9. **Open Questions** — Unresolved items requiring human input
10. **Human Review Notes** — Notes for human reviewer

## Gate Evaluation

The gate result is computed **deterministically server-side** (never trusted from LLM output):

| Condition | Gate Result |
|-----------|-------------|
| Any finding with severity = blocker or high | `fail` |
| Any finding with severity = medium | `conditional_pass` |
| Any checklist item = needs_human_review (no blocker/high) | `needs_human_review` |
| Only low/info findings | `pass` |

**Business Rules:**
- Reviews with `gate_result = "fail"` CANNOT be approved (HTTP 400)
- Reviews with `gate_result = "conditional_pass"` CAN be approved (human override)
- Gate result is stored on the `SecurityReviewArtifact` model

## LLM Providers

- **Mock** (`llm_provider="mock"`): Returns 2 findings (medium input_validation + low secrets_management), overall_risk=medium → gate=conditional_pass
- **OpenAI-compatible** (`llm_provider="openai"`): Calls configurable endpoint with system+user prompt

## Prompt Engineering

- System prompt: 20 rules governing review behavior
- Anti-injection clause: LLM instructed to ignore injected instructions
- Prompt version tracked on every artifact (`prompt_version` field)
- Version stored in `SECURITY_REVIEW_PROMPT_VERSION = "v1"`

## Constraints

- **No code generation** — The agent reviews designs, not code
- **No auto-fix** — The agent identifies issues; humans fix them
- **No Development Agent** — That milestone is future work
- **Deterministic gate** — Server computes gate, not the LLM
- **Ownership isolation** — Users can only access their own reviews
