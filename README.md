# SecureFlow

**Secure AI-assisted software delivery platform.**

SecureFlow helps teams move from idea to deployment through structured, security-aware SDLC workflows with AI agent assistance. Every stage — planning, design, security review, development, code review, testing, deployment readiness — is guided by specialist AI agents and enforced by deterministic stage gates.

## Project Status

🟢 **Milestone 18 complete** — 920+ backend tests passing, frontend builds clean.

## Architecture

```
User → React Frontend → FastAPI Backend → SQLAlchemy/SQLite
                                        → Specialist AI Agents (LLM)
                                        → Deterministic Orchestrator
                                        → Human-in-the-Loop Execution
                                        → Observability & Run History
                                        → Unified Policy Engine
                                        → Release Governance
```

## Quick Start

### Prerequisites

- Python 3.10+
- Node.js 18+

### Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt --trusted-host pypi.org --trusted-host files.pythonhosted.org
cp ../.env.example ../.env   # edit as needed
uvicorn app.main:app --reload --port 8000
```

Verify: http://localhost:8000/health

### Frontend

```powershell
cd frontend
npm install
npm run dev
```

Opens at: http://localhost:5173

### Run Tests

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m pytest -q
```

## SDLC Workflow

SecureFlow enforces a structured lifecycle for every project:

```
Planning → Design → Security Review → Development Plan → Code Review
    → Test Plan → Security Test Plan → Deployment Readiness → Release Ready
```

Each stage has:
- A **specialist AI agent** that generates artifacts (LLM-powered, mock by default)
- **Deterministic gate evaluation** (pass/fail/ready — computed from data, not LLM)
- **Human approval** required before artifacts affect downstream stages
- **Audit logging** for every state change

## Specialist Agents

| Agent | Stage | Gate |
|-------|-------|------|
| Planning Agent | Planning Draft | — |
| Design Handoff Agent | Design Artifact | — |
| Security Design Review Agent | Security Review | pass / fail |
| Development Agent | Development Plan | — |
| Code Review Agent | Code Review | pass / needs_revision / fail |
| Test Agent | Test Plan | — |
| Security Test Agent | Security Test Plan | ready / not_ready |
| Deployment Readiness Agent | Deployment Readiness | ready / not_ready |

## Orchestrator

The SDLC Orchestrator (Milestone 11) evaluates a project's lifecycle state deterministically:
- Computes current stage, completion %, and gate results from the artifact chain
- Recommends the next valid action
- Optional LLM guidance labeled as advisory only
- Creates Orchestration Snapshots for audit

## Human-in-the-Loop Execution

The Agent Execution workflow (Milestone 12) enables controlled specialist agent execution:
- User creates an execution request for the next valid action
- User provides required inputs
- User explicitly approves the request (state re-checked)
- User explicitly triggers execution (state re-checked again)
- Generated artifacts still require their own separate human approval
- Stale requests are automatically blocked

## Observability & Run History

The Observability layer (Milestone 13) provides execution monitoring:
- Chronological event timeline per execution request
- Aggregate metrics (success/failure/stale rates, durations, agent breakdowns)
- Deterministic failure categories (13 safe categories)
- Safe debug summaries (no raw prompts, completions, or secrets)
- Filterable event list by action type, agent, status
- Append-only event model recorded at every status transition

## Unified Policy Engine

The Policy Engine (Milestone 14) provides centralized safety enforcement:
- Deterministic allow/deny/needs_human_review decisions
- Prompt-injection detection (16 pattern heuristics)
- Secret-like content scanning (API keys, JWTs, DB URLs)
- Policy decisions are project-scoped, audited, and never LLM-driven
- Integrates with orchestrator, execution, and observability

## Release Governance

The Release Governance layer (Milestone 15) manages release approvals:
- Deterministic eligibility from all upstream artifact gates
- Release proposals with human approve/reject/acknowledge flow
- Immutable decision history (append-only audit trail)
- Policy and deployment readiness gate enforcement
- No automatic deployment — governance records only

## Project Structure

```
secureflow/
├── .env.example
├── README.md
├── agents/                          # Agent instruction files
│   ├── planning.agent.md
│   ├── design.agent.md
│   ├── security-design-review.agent.md
│   ├── development.agent.md
│   ├── code-review.agent.md
│   ├── test.agent.md
│   ├── security-test.agent.md
│   ├── sdlc-orchestrator.agent.md
│   ├── human-in-the-loop-execution.agent.md
│   ├── agent-execution-observability.agent.md
│   ├── unified-policy-engine.agent.md
│   └── release-governance.agent.md
├── docs/
│   ├── agents/                      # Agent MVP specs
│   ├── product/                     # Milestone docs
│   ├── security/                    # Security models
│   ├── testing/                     # Test plans
│   ├── architecture/
│   └── deployment/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI app
│   │   ├── models.py                # SQLAlchemy models
│   │   ├── config.py                # Settings
│   │   ├── database.py              # DB engine
│   │   ├── auth/                    # JWT auth
│   │   ├── projects/                # Project CRUD
│   │   ├── work_items/              # Work items
│   │   ├── audit/                   # Audit logging
│   │   ├── planning/                # Planning Agent
│   │   ├── design/                  # Design Handoff Agent
│   │   ├── security_reviews/        # Security Review Agent
│   │   ├── development/             # Development Agent
│   │   ├── code_reviews/            # Code Review Agent
│   │   ├── test_plans/              # Test Agent
│   │   ├── security_test_plans/     # Security Test Agent
│   │   ├── deployment_readiness/    # Deployment Readiness Agent
│   │   ├── orchestration/           # SDLC Orchestrator
│   │   ├── agent_execution/         # Human-in-the-Loop Execution
│   │   ├── observability/           # Execution Observability & Metrics
│   │   ├── policy_engine/           # Unified Policy Engine
│   │   ├── release_governance/      # Release Governance
│   │   ├── agents/                  # LLM providers, prompts, parsers
│   │   └── security/                # Auth dependencies
│   └── tests/                       # 885 pytest tests
└── frontend/
    └── src/
        ├── api/                     # API clients
        ├── auth/                    # Auth context
        ├── components/              # Shared layout & design system
        ├── pages/                   # All UI pages
        ├── styles/                  # Global CSS design system
        └── routes/                  # Protected routes
```

## Milestones

| # | Milestone | Status |
|---|-----------|--------|
| 0 | Project Foundation | ✅ |
| 1 | Auth & User Foundation | ✅ |
| 2 | Projects & Work Items | ✅ |
| 3 | Planning Agent MVP | ✅ |
| 4 | Design Handoff Agent MVP | ✅ |
| 5 | Security Design Review Agent MVP | ✅ |
| 6 | Development Agent MVP | ✅ |
| 7 | Code Review Agent MVP | ✅ |
| 8 | Test Agent MVP | ✅ |
| 9 | Security Test Agent MVP | ✅ |
| 10 | Deployment Readiness Agent MVP | ✅ |
| 11 | SDLC Orchestrator Agent MVP | ✅ |
| 12 | Human-in-the-Loop Execution MVP | ✅ |
| 13 | Agent Execution Observability MVP | ✅ |
| 14 | Unified Policy Engine MVP | ✅ |
| 15 | Release Governance MVP | ✅ |
| 16 | Deployment Execution Governance MVP | ✅ |
| 17 | Operations Dashboard & Compliance MVP | ✅ |
| 18 | Final Hardening & Regression MVP | ✅ |

## Configuration

Copy `.env.example` to `.env`. Key variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `LLM_PROVIDER` | `mock` | LLM backend: `mock` or `openai` |
| `LLM_API_KEY` | `change-me` | API key for LLM provider |
| `JWT_SECRET_KEY` | `CHANGE_ME...` | JWT signing secret |
| `DATABASE_URL` | SQLite | Database connection |
| `AGENT_EXECUTION_ALLOW_AUTORUN` | `false` | Must remain false in MVP |

See [.env.example](.env.example) for all variables.

## Security

- JWT authentication on all protected endpoints
- Project ownership enforced on every query
- Deterministic gates — LLM output cannot override stage decisions
- Human approval mandatory for execution and artifact promotion
- Raw diffs not stored by default
- No API keys or secrets in responses or audit logs
- Input validation via Pydantic schemas
- Audit logging for every state change
- See [docs/security/](docs/security/) for detailed security models
