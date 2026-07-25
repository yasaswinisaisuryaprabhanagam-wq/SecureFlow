# SecureFlow — Architecture Overview

## System Architecture

SecureFlow follows a standard three-tier web architecture with an additional agent layer.

```
┌─────────────────────────────────────────────────────┐
│                    Frontend                          │
│              React + TypeScript + Vite               │
│                  (Port 5173)                         │
└─────────────────────┬───────────────────────────────┘
                      │ HTTP/REST
┌─────────────────────▼───────────────────────────────┐
│                    Backend                           │
│              FastAPI + Python 3.11+                  │
│                  (Port 8000)                         │
│                                                     │
│  ┌──────────┐  ┌──────────┐  ┌──────────────────┐  │
│  │   Auth   │  │  Projects │  │   Agent Layer    │  │
│  │  Module  │  │  Module   │  │ (Planning, etc.) │  │
│  └──────────┘  └──────────┘  └──────────────────┘  │
│                                                     │
│  ┌──────────────────────────────────────────────┐   │
│  │              Security Layer                   │   │
│  │  (JWT, password hashing, authorization)       │   │
│  └──────────────────────────────────────────────┘   │
│                                                     │
│  ┌──────────────────────────────────────────────┐   │
│  │              Audit Layer                      │   │
│  │  (action logging, change tracking)            │   │
│  └──────────────────────────────────────────────┘   │
└─────────────────────┬───────────────────────────────┘
                      │ SQLAlchemy ORM
┌─────────────────────▼───────────────────────────────┐
│                   Database                          │
│                 PostgreSQL                           │
│                (Port 5432)                           │
└─────────────────────────────────────────────────────┘
```

## Key Architectural Decisions

1. **Monolithic backend** — Single FastAPI app with modular internal structure. Microservices are premature at this stage.
2. **REST API** — Simple, well-understood. GraphQL not needed for MVP.
3. **Agent layer inside backend** — Agents are Python services within the backend, not separate processes. Keeps deployment simple.
4. **PostgreSQL** — Production-grade relational database. SQLite supported for quick local testing.
5. **JWT stateless auth** — Simple, scalable. No session store needed.

## Module Boundaries

| Module | Responsibility |
|--------|---------------|
| `auth` | Signup, login, token management |
| `users` | User profile management |
| `projects` | Project CRUD, ownership |
| `work_items` | Epics, stories, tasks, acceptance criteria |
| `agents` | AI agent services (planning, design, etc.) |
| `audit` | Action logging |
| `security` | Password hashing, JWT, auth dependencies |
| `common` | Shared utilities, base models |

## Data Flow

1. User interacts with React frontend
2. Frontend sends authenticated HTTP requests to FastAPI backend
3. Backend validates input (Pydantic), checks auth (JWT), enforces authorization
4. Backend performs business logic, persists to PostgreSQL
5. Sensitive actions trigger audit log entries
6. Agent requests are processed, outputs stored as drafts
7. Response returned to frontend

## Security Architecture

- All protected endpoints require valid JWT in Authorization header
- JWT contains user ID and expiration
- Passwords hashed with bcrypt (never stored in plaintext)
- Ownership checks on every resource access
- CORS restricted to frontend origin
- Input validated at API boundary with Pydantic
