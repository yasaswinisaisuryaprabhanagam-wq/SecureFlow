# SecureFlow — Deployment Strategy

## Current Stage: Local Development

SecureFlow is in early development. Deployment is local only.

## Local Development Setup

### Components
1. **Backend** — FastAPI running via uvicorn (port 8000)
2. **Frontend** — Vite dev server (port 5173)
3. **Database** — PostgreSQL via Docker or SQLite for quick testing

### Docker Compose (Future)
A `docker-compose.yml` will provide:
- PostgreSQL container
- Backend container
- Frontend container (or served by backend)

## Production Deployment (Future)

### Target Architecture
- Containerized backend (Docker)
- Static frontend build served via CDN or container
- Managed PostgreSQL (or containerized)
- Reverse proxy (nginx or cloud load balancer)
- HTTPS termination at proxy layer

### Deployment Checklist

Before any deployment:
- [ ] All tests pass
- [ ] No secrets in source code
- [ ] Environment variables validated at startup
- [ ] Database migrations reviewed and tested
- [ ] CORS configured for production domain only
- [ ] HTTPS assumed (no HTTP in production)
- [ ] Health check endpoint responsive
- [ ] Rollback plan documented
- [ ] Release notes written

### Rollback Plan
1. Keep previous container image tagged
2. Database migrations must be backward-compatible or have down migrations
3. Feature flags for risky changes (future)
4. Monitor health check after deploy

### Environment Variables
All configuration via environment variables:
- Validated at application startup
- Missing required vars → app refuses to start
- Sensitive vars never logged

## Milestone-Based Deployment Evolution

| Milestone | Deployment |
|-----------|-----------|
| 0 | Local dev only (uvicorn + vite dev) |
| 1 | Local dev, optional Docker Compose |
| 2 | Docker Compose recommended |
| 3 | Docker Compose standard |
| 4+ | Container registry + orchestration planning |
