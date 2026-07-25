# SecureFlow — Planning Agent Specification

## Overview

The Planning Agent is the first AI agent in SecureFlow. It converts raw product ideas or feature requests into structured, security-aware project plans.

## Purpose

Help users break down vague feature requests into actionable, well-structured plans with security considerations built in from the start.

## Input

The Planning Agent accepts:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `feature_description` | string | Yes | Free-text description of the feature or idea |
| `project_id` | UUID | Yes | The project this plan belongs to |
| `context` | string | No | Additional context (existing features, constraints) |
| `priority` | enum | No | High, Medium, Low |

## Output

The Planning Agent produces a structured plan:

```json
{
  "summary": "One-paragraph summary of the feature",
  "goals": ["What this feature achieves"],
  "non_goals": ["What is explicitly out of scope"],
  "personas": ["Which user roles are affected"],
  "scope": "Concise scope definition",
  "assumptions": ["Assumptions made during planning"],
  "risks": ["Identified risks"],
  "security_considerations": [
    {
      "category": "authentication|authorization|data|input|audit",
      "description": "What security concern exists",
      "mitigation": "How to address it"
    }
  ],
  "epics": [
    {
      "title": "Epic title",
      "description": "Epic description",
      "stories": [
        {
          "title": "As a [role], I want [goal] so that [benefit]",
          "acceptance_criteria": ["Given/When/Then or checklist items"],
          "security_acceptance_criteria": ["Security-specific criteria"],
          "tasks": [
            {
              "title": "Implementation task",
              "estimated_complexity": "small|medium|large"
            }
          ]
        }
      ]
    }
  ],
  "open_questions": ["Unresolved questions needing human input"],
  "design_handoff": {
    "summary": "What the Design Agent needs to know",
    "key_decisions_needed": ["Decisions for design phase"],
    "technical_constraints": ["Known constraints"]
  }
}
```

## Workflow

1. User submits a feature description via the frontend
2. Backend validates input, authenticates user, checks project ownership
3. Planning Agent service constructs a prompt with the input and project context
4. LLM provider is called with the structured prompt
5. Response is parsed into the Pydantic output schema
6. If parsing fails, a safe error is returned (no raw LLM output exposed)
7. Draft plan is saved to database with status `draft`
8. User reviews the plan in the frontend
9. User can approve, reject, or request regeneration
10. Approved plans become available for Design Agent handoff

## Security Rules

1. Plans are user-scoped — users can only see/edit their own project plans
2. Agent output is always a draft until explicitly approved
3. Raw LLM responses are never exposed to the frontend
4. Feature descriptions are sanitized before prompt construction
5. Agent cannot modify existing approved artifacts
6. All plan generation actions are audit-logged

## Approval Rules

- Draft plans require explicit user approval before advancing to design
- Rejected plans can include feedback for regeneration
- Approval creates an audit log entry

## Stop Conditions

The agent stops and returns partial output or an error if:
- LLM response cannot be parsed into the expected schema
- LLM provider returns an error
- Input exceeds maximum allowed length
- Project does not exist or user lacks access

## Quality Criteria

A good plan output:
- Has at least one epic with at least one story
- Every story has acceptance criteria
- Security considerations are present (not empty)
- No placeholder text like "TODO" or "TBD" in the output
- Open questions capture genuine unknowns

## Future Enhancements

1. Include existing project context in prompts (stories already created)
2. Support iterative refinement with follow-up questions
3. Confidence scoring on generated plans
4. Integration with Security Planning Agent for deeper threat analysis
