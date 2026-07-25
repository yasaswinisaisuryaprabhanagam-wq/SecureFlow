# Authorization Model

## Overview

SecureFlow uses an **ownership-based** authorization model. Each authenticated user owns the resources they create and cannot access resources owned by other users.

## Authentication

- **Mechanism**: JWT Bearer tokens (HS256)
- **Token lifetime**: 30 minutes
- **Extraction**: `HTTPBearer` dependency in FastAPI
- **User resolution**: Token `sub` claim → User lookup by ID

## Authorization Rules

### Resource Ownership Chain

```
User
 └── Project (owner_id = user.id)
      └── Work Item (project_id = project.id)
           ├── Acceptance Criterion (work_item_id = work_item.id)
           └── Security Requirement (work_item_id = work_item.id)
```

### Enforcement Points

| Resource | Check |
|----------|-------|
| Project | `project.owner_id == current_user.id` |
| Work Item | `work_item.project.owner_id == current_user.id` |
| Acceptance Criterion | `criterion.work_item.project.owner_id == current_user.id` |
| Security Requirement | `requirement.work_item.project.owner_id == current_user.id` |
| Audit Log | `project.owner_id == current_user.id` |

### Access Patterns

| Operation | Authorization |
|-----------|--------------|
| Create project | Any authenticated user |
| List projects | Returns only user's own projects |
| Read/Update/Delete project | Owner only |
| Create work item | Project owner only |
| List work items | Project owner only |
| Read/Update/Delete work item | Project owner only (via project) |
| CRUD acceptance criteria | Project owner only (via work item → project) |
| CRUD security requirements | Project owner only (via work item → project) |
| View audit log | Project owner only |

## Error Responses

- **401 Unauthorized**: Missing or invalid JWT token
- **404 Not Found**: Resource doesn't exist OR user doesn't own it (prevents enumeration)

## Implementation Details

- Service layer functions accept `user_id` parameter
- Queries filter by ownership at the database level
- 404 returned for both "not found" and "not authorized" to prevent resource enumeration
- No role-based access control yet (all users have equal permissions on their own resources)

## Future Considerations

- Team/organization model with shared project access
- Role-based permissions (admin, developer, viewer)
- Fine-grained work item assignment
