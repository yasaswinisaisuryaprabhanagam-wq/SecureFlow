# Milestone 4 — Design Handoff Agent

## Goal
Transform an approved planning draft into a structured technical design document using an AI agent.

## Acceptance Criteria

1. ✅ Design Agent service module created (`design_agent.py`, `design_schemas.py`, `design_prompts.py`, `design_parser.py`)
2. ✅ `DesignAgentOutput` Pydantic schema validates architecture, components, APIs, data model, security, threats, implementation plan
3. ✅ Enum validation for `ArchitectureStyle`, `ComponentLayer`, `HttpMethod`, `ThreatCategory`, `ThreatImpact`
4. ✅ System prompt includes anti-injection rules for untrusted planning content
5. ✅ `parse_design_agent_output()` extracts JSON from raw text, code fences, or surrounding text
6. ✅ `DesignOutputParseError` raised on invalid/empty output
7. ✅ `MockDesignLLMProvider` returns deterministic valid design output
8. ✅ `OpenAICompatibleDesignLLMProvider` supports real LLM backends
9. ✅ `DesignArtifact` SQLAlchemy model with all required fields
10. ✅ Design can ONLY be generated from an approved planning draft (HTTP 400 otherwise)
11. ✅ POST generate endpoint returns 201 with full design output
12. ✅ GET list endpoint returns artifacts for project
13. ✅ GET detail endpoint returns artifact with output JSON
14. ✅ POST approve endpoint transitions status to "approved"
15. ✅ POST reject endpoint transitions status to "rejected"
16. ✅ Cannot approve/reject artifacts not in "generated" status
17. ✅ Ownership isolation — users can only access their own project's artifacts
18. ✅ Cross-user access returns 404 (not 403)
19. ✅ Audit logging on generate, approve, reject actions
20. ✅ Failed LLM calls create artifact with status "failed" and error_message
21. ✅ No API keys or secrets leak in responses
22. ✅ `design_agent_prompt_version` config setting added
23. ✅ Design router included in main.py
24. ✅ Frontend API client (`api/design.ts`) with all 5 operations
25. ✅ Frontend `DesignPage` with form, artifact list, detail view, approve/reject
26. ✅ Design page linked from ProjectDetailPage
27. ✅ Route `/projects/:projectId/design` registered in App.tsx
28. ✅ 14 schema validation tests pass
29. ✅ 9 parser tests pass
30. ✅ 14 API endpoint tests pass (including monkeypatch LLM failure test)
31. ✅ 10 security/ownership tests pass (including audit log verification)
32. ✅ Frontend builds without TypeScript errors
33. ✅ Documentation: agent spec, security doc, test plan, product doc

## Test Summary
- 46 new M4 tests
- 150 total tests (all passing)
- Frontend build clean
