# Milestone 2 – Projects & Work Items

## Overview

Milestone 2 introduces the core project management capabilities to SecureFlow:
- Authenticated users can create, list, view, update, and delete **projects**
- Within each project, users manage **work items** (epics, stories, tasks)
- Each work item can have **acceptance criteria** and **security requirements**
- All state-changing operations are recorded in a per-project **audit log**

## Data Model

### Project
| Field | Type | Notes |
|-------|------|-------|
| id | UUID | Primary key |
| name | string (1–100) | Required |
| description | string (≤500) | Optional |
| status | enum | active, archived |
| owner_id | UUID FK → User | |
| created_at / updated_at | datetime | UTC, timezone-aware |

### Work Item
| Field | Type | Notes |
|-------|------|-------|
| id | UUID | Primary key |
| project_id | UUID FK → Project | |
| parent_id | UUID FK → WorkItem | Optional (same project) |
| item_type | enum | epic, story, task |
| title | string (1–200) | Required |
| description | text | Optional |
| status | enum | backlog → done (8 values) |
| priority | enum | low, medium, high, critical |
| created_at / updated_at | datetime | UTC |

### Acceptance Criterion
| Field | Type | Notes |
|-------|------|-------|
| id | UUID | Primary key |
| work_item_id | UUID FK → WorkItem | |
| text | string (1–500) | Required |
| is_completed | bool | Default false |

### Security Requirement
| Field | Type | Notes |
|-------|------|-------|
| id | UUID | Primary key |
| work_item_id | UUID FK → WorkItem | |
| category | enum | 9 values (auth, input_validation, etc.) |
| requirement | string (1–1000) | Required |
| status | enum | identified → not_applicable (5 values) |

### Audit Log
| Field | Type | Notes |
|-------|------|-------|
| id | UUID | Primary key |
| project_id | UUID FK → Project | |
| user_id | UUID FK → User | |
| entity_type | string | project, work_item, etc. |
| entity_id | UUID | The affected entity |
| action | string | created, updated, deleted |
| metadata_json | text | JSON details of the change |
| created_at | datetime | UTC |

## API Endpoints

### Projects
| Method | Path | Description |
|--------|------|-------------|
| POST | /api/projects | Create a project |
| GET | /api/projects | List current user's projects |
| GET | /api/projects/{id} | Get project detail |
| PATCH | /api/projects/{id} | Update project |
| DELETE | /api/projects/{id} | Delete project |

### Work Items
| Method | Path | Description |
|--------|------|-------------|
| POST | /api/projects/{pid}/work-items | Create work item |
| GET | /api/projects/{pid}/work-items | List project work items |
| GET | /api/work-items/{id} | Get work item |
| PATCH | /api/work-items/{id} | Update work item |
| DELETE | /api/work-items/{id} | Delete work item |

### Acceptance Criteria
| Method | Path | Description |
|--------|------|-------------|
| POST | /api/work-items/{id}/acceptance-criteria | Add criterion |
| GET | /api/work-items/{id}/acceptance-criteria | List criteria |
| PATCH | /api/acceptance-criteria/{id} | Update criterion |
| DELETE | /api/acceptance-criteria/{id} | Delete criterion |

### Security Requirements
| Method | Path | Description |
|--------|------|-------------|
| POST | /api/work-items/{id}/security-requirements | Add requirement |
| GET | /api/work-items/{id}/security-requirements | List requirements |
| PATCH | /api/security-requirements/{id} | Update requirement |
| DELETE | /api/security-requirements/{id} | Delete requirement |

### Audit Log
| Method | Path | Description |
|--------|------|-------------|
| GET | /api/projects/{pid}/audit | List audit entries (newest first) |

## Frontend Pages

- **ProjectsPage** (`/projects`): List projects, create new, delete
- **ProjectDetailPage** (`/projects/:projectId`): View project, manage work items, AC, SR, view audit log
- **DashboardPage** (`/dashboard`): Updated with link to projects

## Security Considerations

- All endpoints require valid JWT authentication
- Project ownership enforced: users can only access their own projects
- Work items, AC, and SR ownership validated via project ownership chain
- All mutations generate audit log entries
- Input validation via Pydantic schemas with length constraints
- No secrets stored in frontend code
