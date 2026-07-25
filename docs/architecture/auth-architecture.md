# SecureFlow — Auth Architecture

## Overview

SecureFlow uses stateless JWT-based authentication with bcrypt password hashing.

## Components

| Component | File | Responsibility |
|-----------|------|---------------|
| Password hashing | `app/security/password.py` | bcrypt hash + verify via passlib |
| JWT tokens | `app/security/jwt.py` | Create/decode HS256 signed tokens |
| Auth dependency | `app/security/dependencies.py` | FastAPI `Depends()` to extract current user |
| Auth schemas | `app/auth/schemas.py` | Pydantic request/response validation |
| Auth service | `app/auth/service.py` | Business logic: create user, authenticate |
| Auth router | `app/auth/router.py` | HTTP endpoints: signup, login, me |

## Endpoints

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | `/api/auth/signup` | Public | Create a new user account |
| POST | `/api/auth/login` | Public | Authenticate and get JWT token |
| GET | `/api/auth/me` | Bearer token | Get current user profile |

## Authentication Flow

```
1. User submits email + password to /api/auth/signup
2. Server validates input (Pydantic), checks duplicate email
3. Password is hashed with bcrypt (never stored as plaintext)
4. User record saved to database
5. User logs in via /api/auth/login with email + password
6. Server verifies credentials (constant-time bcrypt comparison)
7. Server creates a JWT containing user ID + expiration
8. Client stores token and sends it as "Authorization: Bearer <token>"
9. Protected endpoints decode the JWT to identify the user
```

## Security Decisions

| Decision | Rationale |
|----------|-----------|
| bcrypt for passwords | Industry standard, includes salt, adjustable cost factor |
| HS256 JWT with 30-min expiry | Simple stateless auth; short window limits stolen token impact |
| Same error for wrong email/password | Prevents user enumeration attacks |
| Email normalized to lowercase | Prevents duplicate accounts via case variations |
| `hashed_password` excluded from responses | Pydantic `UserResponse` only exposes safe fields |
| Bearer token in Authorization header | Avoids CSRF risks associated with cookies |
| Inactive users rejected at auth | Disabled accounts cannot authenticate |

## Configuration

All auth config is in environment variables (see `.env.example`):

- `JWT_SECRET_KEY` — Signing key (must be changed from default)
- `JWT_ALGORITHM` — HS256
- `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` — 30 (default)

## Known Limitations (MVP)

- No refresh tokens (user must re-login after expiry)
- No rate limiting on login attempts
- No email verification
- No password reset flow
- No account lockout after failed attempts
