# SecureFlow — Glossary

## Core Terms

| Term | Definition |
|------|-----------|
| **SecureFlow** | The secure AI-assisted software delivery platform |
| **SDLC** | Software Development Life Cycle — the stages from planning to deployment |
| **Work Item** | A generic term for any trackable unit of work (epic, story, task) |
| **Epic** | A large body of work that can be broken into user stories |
| **User Story** | A feature described from the user's perspective |
| **Task** | A concrete implementation step within a user story |
| **Acceptance Criteria** | Conditions that must be met for a story/task to be considered complete |
| **Security Requirement** | A security condition attached to a work item |

## Agent Terms

| Term | Definition |
|------|-----------|
| **Agent** | An AI service with a specific purpose, strict scope, and defined input/output contracts |
| **Planning Agent** | Converts feature descriptions into structured, security-aware plans |
| **Design Agent** | Converts approved plans into architecture and API designs |
| **Draft** | An agent output that has not yet been approved by a human |
| **Approval** | Human confirmation that an agent output is acceptable |
| **Handoff Package** | A structured artifact passed from one agent/stage to the next |

## Security Terms

| Term | Definition |
|------|-----------|
| **Audit Trail** | A log of who did what, when, and on which resource |
| **JWT** | JSON Web Token — used for stateless authentication |
| **Authorization** | Verifying a user has permission to perform an action |
| **Authentication** | Verifying a user's identity |
| **Least Privilege** | Giving users/agents only the minimum access needed |
| **Threat Model** | A structured analysis of potential security threats |

## Architecture Terms

| Term | Definition |
|------|-----------|
| **ADR** | Architecture Decision Record — documents a significant design choice |
| **Endpoint** | A specific URL path on the backend API |
| **Schema** | A structured definition of data shape (Pydantic model) |
| **Migration** | A versioned change to the database schema |
