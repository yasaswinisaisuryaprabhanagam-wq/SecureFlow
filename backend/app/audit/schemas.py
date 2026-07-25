"""Pydantic schemas for audit log."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class AuditLogResponse(BaseModel):
    id: str
    entity_type: str
    entity_id: str
    action: str
    metadata_json: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}
