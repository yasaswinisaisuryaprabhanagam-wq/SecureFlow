# SecureFlow — Testing Strategy

## Philosophy

Testing validates that the system works correctly, securely, and does not regress.

Tests are mandatory for all backend logic. Frontend testing starts with build verification and grows over time.

## Backend Testing

### Framework
- **pytest** with async support (`pytest-asyncio`)
- **httpx** for async HTTP client testing against FastAPI

### Test Categories

| Category | Purpose | Example |
|----------|---------|---------|
| Unit | Test individual functions/services | Password hashing produces valid hash |
| Integration | Test endpoint behavior | POST /auth/signup creates user |
| Security | Test auth/authz enforcement | Request without token returns 401 |
| Validation | Test input rejection | Invalid email format returns 422 |
| Agent | Test agent output parsing | Mock LLM response parses into schema |

### Naming Convention
- Files: `test_<module>.py`
- Functions: `test_<action>_<scenario>()`
- Example: `test_login_invalid_password_returns_401()`

### Coverage Targets (Progressive)
- Milestone 0: Health endpoint test exists
- Milestone 1: Auth endpoints fully tested (happy + error paths)
- Milestone 2: CRUD + authorization tests
- Milestone 3: Agent output parsing tests with mocked LLM

## Frontend Testing

### Milestone 0-1
- Build succeeds without errors (`npm run build`)
- TypeScript compiles without errors

### Milestone 2+
- Component tests with Vitest + React Testing Library
- Accessibility checks (semantic HTML, ARIA labels)

## Security Testing Checklist

For every protected endpoint:
- [ ] Request without token → 401
- [ ] Request with expired token → 401
- [ ] Request with invalid token → 401
- [ ] Request to another user's resource → 403
- [ ] Invalid input → 422 (not 500)
- [ ] Sensitive action → audit log created

## Running Tests

```bash
# Backend
cd backend
pytest -v

# Frontend build check
cd frontend
npm run build
```

## CI Integration (Future)

Tests will run on every PR via GitHub Actions:
1. Backend: `pytest --tb=short`
2. Frontend: `npm run build && npm run lint`
3. Security: dedicated security test suite
