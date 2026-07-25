# SecureFlow — MVP Scope

## MVP Definition

The Minimum Viable Product delivers a working secure project management system with AI-assisted planning.

## In Scope (MVP)

### Authentication & Users
- User signup with email/password
- User login with JWT tokens
- User logout (token invalidation)
- User profile viewing/editing
- Secure password hashing (bcrypt)

### Projects & Work Items
- Project creation, listing, updating
- Epics within a project
- User stories within an epic
- Tasks within a story
- Acceptance criteria per story/task
- Security requirements per work item
- SDLC status tracking (planning → design → development → review → testing → deployed)

### Planning Agent
- Accept feature description as input
- Generate structured plan (epics, stories, tasks, acceptance criteria)
- Include security considerations in output
- Save as draft until approved
- User-scoped (users see only their drafts)

### Audit & Security
- Audit trail for all sensitive actions
- Authorization enforcement (users access only their projects)
- Input validation on all endpoints
- Secure error responses (no stack traces in production)

### Infrastructure
- FastAPI backend with PostgreSQL
- React + TypeScript frontend
- Docker Compose for local development
- pytest test suite

## Out of Scope (MVP)

- Team/organization management
- Role-based sharing between users
- Real-time collaboration
- Design Agent, Review Agent, Test Agent, Deployment Agent (future milestones)
- CI/CD pipeline
- Production cloud deployment
- Email verification
- Password reset flow
- OAuth/SSO
- File uploads
- Notifications
