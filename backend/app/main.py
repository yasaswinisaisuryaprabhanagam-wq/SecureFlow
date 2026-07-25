"""SecureFlow backend application entry point."""

import time
from collections import defaultdict
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from app.audit.router import router as audit_router
from app.auth.router import router as auth_router
from app.config import settings
from app.database import Base, engine
from app.design.router import router as design_router
from app.planning.router import router as planning_router
from app.projects.router import router as projects_router
from app.security_reviews.router import router as security_reviews_router
from app.development.router import router as development_router
from app.code_reviews.router import router as code_reviews_router
from app.test_plans.router import router as test_plans_router
from app.security_test_plans.router import router as security_test_plans_router
from app.deployment_readiness.router import router as deployment_readiness_router
from app.orchestration.router import router as orchestration_router
from app.agent_execution.router import router as agent_execution_router
from app.observability.router import router as observability_router
from app.policy_engine.router import router as policy_router
from app.release_governance.router import router as release_governance_router
from app.deployment_execution.router import router as deployment_execution_gov_router
from app.operations_dashboard.router import router as operations_dashboard_router
from app.hardening.router import router as hardening_router
from app.work_items.router import router as work_items_router


# --- Rate limiting (in-memory, per-IP) ---
_rate_limit_store: dict[str, list[float]] = defaultdict(list)
RATE_LIMIT_MAX_REQUESTS = 10  # max requests per window
RATE_LIMIT_WINDOW_SECONDS = 60  # sliding window
RATE_LIMITED_PATHS = frozenset({"/api/auth/login", "/api/auth/signup"})


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Simple in-memory sliding-window rate limiter for auth endpoints."""

    async def dispatch(self, request: Request, call_next):
        if request.url.path not in RATE_LIMITED_PATHS:
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        now = time.monotonic()

        # Clean old entries outside the window
        _rate_limit_store[client_ip] = [
            ts for ts in _rate_limit_store[client_ip]
            if now - ts < RATE_LIMIT_WINDOW_SECONDS
        ]

        if len(_rate_limit_store[client_ip]) >= RATE_LIMIT_MAX_REQUESTS:
            return JSONResponse(
                status_code=429,
                content={"detail": "Too many requests. Please try again later."},
            )

        _rate_limit_store[client_ip].append(now)
        return await call_next(request)


# --- Security headers ---
class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add standard security headers to every response."""

    async def dispatch(self, request: Request, call_next):
        response: Response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), camera=(), microphone=()"
        if not settings.debug:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
            response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'"
        return response


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create database tables on startup (dev only)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(
    title="SecureFlow",
    description="Secure AI-assisted software delivery platform",
    version=settings.app_version,
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
    lifespan=lifespan,
)

# CORS middleware — restricted to configured origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
    allow_headers=["Authorization", "Content-Type"],
)

# Security hardening middlewares
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RateLimitMiddleware)

app.include_router(auth_router)
app.include_router(projects_router)
app.include_router(work_items_router)
app.include_router(planning_router)
app.include_router(design_router)
app.include_router(security_reviews_router)
app.include_router(development_router)
app.include_router(code_reviews_router)
app.include_router(test_plans_router)
app.include_router(security_test_plans_router)
app.include_router(deployment_readiness_router)
app.include_router(orchestration_router)
app.include_router(agent_execution_router)
app.include_router(observability_router)
app.include_router(policy_router)
app.include_router(release_governance_router)
app.include_router(deployment_execution_gov_router)
app.include_router(operations_dashboard_router)
app.include_router(hardening_router)
app.include_router(audit_router)


@app.get("/health")
async def health_check() -> dict:
    """Health check endpoint. Returns service status."""
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
    }
