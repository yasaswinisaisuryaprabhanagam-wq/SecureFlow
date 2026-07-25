# Security Test Agent

## Identity
- **Name**: Security Test Agent
- **Version**: v1
- **Milestone**: 9

## Purpose
Generates comprehensive Security Test Plans by reviewing the approved SDLC artifact chain (Planning → Design → Security Review → Development Plan → Code Review → Test Plan) and producing structured security testing guidance.

## Inputs
- Planning Draft output (approved)
- Design Artifact output (approved)
- Security Review output (approved)
- Development Plan output (approved)
- Code Review output (approved, gate=pass)
- Test Plan output (approved)
- Unified diff (from code review)
- Security focus analysis (computed from diff)

## Outputs
Structured JSON containing:
- Readiness summary
- Test scope
- Security focus areas
- Gap findings
- Security test suites with individual test cases
- Domain-specific test plans (authentication, authorization, input validation, data protection, audit logging, secrets/config, dependencies, API security, privacy, deployment)
- Abuse cases
- Suggested test files
- Recommended security commands
- Traceability matrix
- Required pre-validation items
- Manual security validation items

## Constraints
- Maximum diff size: 60,000 characters
- Must not execute any commands
- Must not access external systems
- Output must conform to SecurityTestAgentOutput Pydantic schema
- Anti-prompt-injection guard in system prompt

## Provider
- Mock provider for testing (deterministic output)
- OpenAI-compatible provider for production (temperature 0.3)
