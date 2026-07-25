# Milestone 9 — Security Test Agent MVP

## Product Summary

Milestone 9 introduces the Security Test Agent, which automatically generates comprehensive Security Test Plans based on the approved SDLC artifact chain. It validates readiness, generates structured output via LLM, evaluates plan quality through an automated gate, and supports approval/rejection workflows.

## User Flow

1. User navigates to an approved Test Plan
2. Clicks "Generate Security Test Plan" with title and diff
3. System validates full chain readiness
4. LLM generates structured security test plan
5. Gate evaluates output quality
6. User reviews and approves/rejects

## Features

- **Readiness evaluation**: Validates all upstream artifacts are approved
- **Security focus detection**: Identifies security-relevant files in the diff
- **Structured output**: 20+ security categories with test cases
- **Automated gate**: Evaluates gap findings to determine approval eligibility
- **Abuse cases**: Attacker-perspective test scenarios
- **Traceability matrix**: Maps requirements to test cases
- **Manual validation items**: Items requiring human verification

## Frontend

- Security Test Plans page accessible from Project Detail
- Form for generating new plans
- List view with status badges
- Detail view with structured output rendering
- Approve/reject actions with permission enforcement

## API

5 REST endpoints for full CRUD + workflow operations.

## Security

- JWT authentication required
- Project ownership isolation
- Audit logging for all mutations
- Input validation with size limits
- LLM output sanitization
