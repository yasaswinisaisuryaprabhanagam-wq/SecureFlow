# ADR-0001: Technology Stack Selection

## Status

Accepted

## Date

2026-06-26

## Context

SecureFlow needs a technology stack that supports:
- Rapid development for an MVP
- Security-first design
- AI agent integration
- Type safety and validation
- Easy local development setup
- Path to production deployment

## Decision

### Backend: Python 3.11+ with FastAPI

**Rationale:**
- FastAPI provides automatic OpenAPI docs, async support, and Pydantic integration
- Python is the dominant language for AI/ML tooling, making agent integration natural
- Pydantic provides robust input validation with minimal boilerplate
- Type hints enable IDE support and catch errors early
- Large ecosystem for security libraries (passlib, python-jose, etc.)

### Database: PostgreSQL with SQLAlchemy

**Rationale:**
- PostgreSQL is production-grade, supports complex queries, and has excellent tooling
- SQLAlchemy provides a mature ORM with migration support (Alembic)
- Parameterized queries prevent SQL injection by default
- JSONB columns available for flexible agent output storage

### Frontend: React + TypeScript + Vite

**Rationale:**
- React is widely understood and has a large component ecosystem
- TypeScript catches type errors at build time
- Vite provides fast development builds and hot module replacement
- Simple setup with minimal configuration

### Authentication: JWT with bcrypt

**Rationale:**
- JWT enables stateless authentication (no session store)
- bcrypt is the industry standard for password hashing
- Simple to implement, well-documented security properties

### Agent Layer: Plain Python services

**Rationale:**
- No heavy frameworks (LangChain, etc.) in initial milestones
- Simple structured prompts with Pydantic schemas
- Provider abstraction allows swapping LLM backends
- Avoids framework lock-in while learning agent patterns

## Alternatives Considered

| Alternative | Reason Not Chosen |
|-------------|-------------------|
| Django | Heavier, less native async, more opinionated |
| Express/Node | Python preferred for AI agent ecosystem |
| MongoDB | Relational model better fits structured SDLC data |
| LangChain | Too heavy for learning; obscures fundamentals |
| Next.js | Backend already in Python; separate frontend is clearer |

## Consequences

- Team must know Python and TypeScript
- Two build systems (Python + Node) to maintain
- Docker Compose needed for local PostgreSQL
- Agent integration straightforward since everything is Python
