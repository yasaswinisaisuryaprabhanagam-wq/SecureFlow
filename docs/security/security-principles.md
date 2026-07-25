# SecureFlow — Security Principles

## Core Principles

### 1. Defense in Depth
Security is enforced at multiple layers: frontend validation, backend validation, database constraints, and infrastructure configuration. No single layer is trusted alone.

### 2. Least Privilege
Every user, agent, and service gets the minimum access required. Users see only their own projects. Agents operate only within their defined scope.

### 3. Secure by Default
The system defaults to secure behavior. CORS is restrictive. Endpoints require auth. Errors do not leak internals.

### 4. Never Trust Input
All input — from users, agents, and external systems — is validated before processing. Pydantic schemas enforce structure. SQL queries use parameterized statements only.

### 5. Secrets Management
- No plaintext passwords stored (bcrypt hashing)
- No secrets in source code
- Environment variables for configuration
- `.env` files excluded from version control

### 6. Audit Everything Sensitive
Every state-changing action on sensitive resources creates an audit log entry with: who, what, when, and on which resource.

### 7. AI Safety
- Agent outputs are treated as drafts until human-approved
- Agents cannot silently modify production artifacts
- Agent actions are logged
- Agent scope is strictly bounded

### 8. Fail Securely
Errors return safe messages to clients. Stack traces and internal details are never exposed in production. Failed auth attempts are logged.

### 9. Validate at System Boundaries
Input validation happens at the API layer (Pydantic), not deep inside business logic. This ensures all entry points are protected.

### 10. Small, Reversible Changes
Prefer small deployments. Include rollback plans. Never make irreversible changes without explicit approval.

## Implementation Checklist

For every feature implementation, verify:

- [ ] No hardcoded secrets
- [ ] Input validated with Pydantic
- [ ] Auth required on protected endpoints
- [ ] User can only access own resources
- [ ] Sensitive actions create audit logs
- [ ] Error responses are safe (no internals leaked)
- [ ] Tests cover auth/authz scenarios
- [ ] Agent outputs marked as drafts
