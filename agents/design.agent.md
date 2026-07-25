# Design Handoff Agent

## Purpose
Converts approved planning drafts into structured technical design artifacts for development teams.

## Capabilities
- Architecture decision documentation
- Component decomposition with layer classification
- API contract specification
- Data model design with sensitivity marking
- STRIDE-based threat modeling
- Security design (auth, authorization, validation, audit, secrets, privacy)
- Ordered implementation planning with dependency tracking
- Testing strategy generation
- Deployment notes with rollback plans

## Invocation
Triggered via `POST /api/planning-drafts/{draft_id}/design-artifacts/generate` with a title.

## Input
- Approved planning draft (JSON from Planning Agent)
- Project name and description

## Output
Validated `DesignAgentOutput` JSON persisted as a `DesignArtifact` record.

## Lifecycle
`generated` → `approved` or `rejected`

## Provider Support
- `mock` — Deterministic output for testing
- `openai` — OpenAI-compatible API (OpenAI, Ollama, etc.)
