# Audit Logging

## Overview

SecureFlow records an immutable audit trail for all state-changing operations within a project. This provides accountability, traceability, and supports compliance requirements.

## What Is Logged

Every create, update, and delete operation on the following entities generates an audit entry:
- Projects
- Work Items
- Acceptance Criteria
- Security Requirements

## Audit Entry Structure

| Field | Description |
|-------|-------------|
| id | Unique identifier (UUID) |
| project_id | The project this entry belongs to |
| user_id | The user who performed the action |
| entity_type | Type of entity affected (e.g., "project", "work_item") |
| entity_id | ID of the affected entity |
| action | Operation performed: "created", "updated", "deleted" |
| metadata_json | JSON string with operation details |
| created_at | Timestamp (UTC) |

## Metadata Content

The `metadata_json` field captures context about the change:

### Create Operations
```json
{"name": "My Project", "status": "active"}
```

### Update Operations
```json
{"updated_fields": ["name", "description"]}
```

### Delete Operations
```json
{}
```

## Access Control

- Audit log entries are read-only via the API
- Only the project owner can view the audit log for their project
- Entries cannot be modified or deleted through the API

## API Endpoint

```
GET /api/projects/{project_id}/audit
```

Returns entries sorted by `created_at` descending (newest first).

## Implementation

- Audit entries are created in the service layer alongside the primary operation
- Both the mutation and the audit entry are committed in the same database transaction
- This ensures consistency: if the operation fails, no audit entry is created

## Storage

- Stored in the `audit_logs` database table
- No automatic cleanup/rotation configured (suitable for current scale)
- Future: consider archiving old entries or time-based partitioning for large deployments

## Security Properties

- **Integrity**: Entries are append-only via application logic
- **Non-repudiation**: Each entry records the authenticated user
- **Completeness**: Service layer ensures all mutations generate entries
- **Confidentiality**: Access restricted to project owner
