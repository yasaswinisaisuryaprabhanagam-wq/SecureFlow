"""Pydantic schemas for work items, acceptance criteria, and security requirements."""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


# --- Enums ---

class ItemType(str, Enum):
    epic = "epic"
    story = "story"
    task = "task"


class WorkItemStatus(str, Enum):
    planned = "planned"
    in_design = "in_design"
    in_development = "in_development"
    in_review = "in_review"
    in_testing = "in_testing"
    ready_to_deploy = "ready_to_deploy"
    deployed = "deployed"
    blocked = "blocked"


class Priority(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class SecurityCategory(str, Enum):
    authentication = "authentication"
    authorization = "authorization"
    input_validation = "input_validation"
    data_protection = "data_protection"
    audit_logging = "audit_logging"
    privacy = "privacy"
    secrets = "secrets"
    dependency_security = "dependency_security"
    other = "other"


class SecurityReqStatus(str, Enum):
    draft = "draft"
    approved = "approved"
    implemented = "implemented"
    verified = "verified"
    not_applicable = "not_applicable"


# --- Work Item Schemas ---

class WorkItemCreate(BaseModel):
    item_type: ItemType
    title: str = Field(min_length=1, max_length=500)
    description: Optional[str] = Field(default=None, max_length=5000)
    status: WorkItemStatus = WorkItemStatus.planned
    priority: Priority = Priority.medium
    parent_id: Optional[str] = None


class WorkItemUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=500)
    description: Optional[str] = Field(default=None, max_length=5000)
    status: Optional[WorkItemStatus] = None
    priority: Optional[Priority] = None
    parent_id: Optional[str] = None


class WorkItemResponse(BaseModel):
    id: str
    project_id: str
    parent_id: Optional[str]
    item_type: str
    title: str
    description: Optional[str]
    status: str
    priority: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# --- Acceptance Criterion Schemas ---

class AcceptanceCriterionCreate(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


class AcceptanceCriterionUpdate(BaseModel):
    text: Optional[str] = Field(default=None, min_length=1, max_length=2000)
    is_completed: Optional[bool] = None


class AcceptanceCriterionResponse(BaseModel):
    id: str
    work_item_id: str
    text: str
    is_completed: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# --- Security Requirement Schemas ---

class SecurityRequirementCreate(BaseModel):
    category: SecurityCategory
    requirement: str = Field(min_length=1, max_length=2000)
    status: SecurityReqStatus = SecurityReqStatus.draft


class SecurityRequirementUpdate(BaseModel):
    category: Optional[SecurityCategory] = None
    requirement: Optional[str] = Field(default=None, min_length=1, max_length=2000)
    status: Optional[SecurityReqStatus] = None


class SecurityRequirementResponse(BaseModel):
    id: str
    work_item_id: str
    category: str
    requirement: str
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
