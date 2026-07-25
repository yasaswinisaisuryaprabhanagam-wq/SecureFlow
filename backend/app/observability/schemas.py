"""Pydantic schemas for observability API responses."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class EventDetail(BaseModel):
    event_id: str
    event_type: str
    event_category: str
    event_status: str
    message: str
    created_at: Optional[str] = None
    duration_ms: Optional[int] = None
    attempt_number: int = 1
    safe_details: dict = Field(default_factory=dict)


class EventGroup(BaseModel):
    request_id: str
    events: list[EventDetail] = Field(default_factory=list)


class TimelineEntry(BaseModel):
    request_id: str
    title: str
    action_type: str
    specialist_agent: str
    target_stage: str
    status: str
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    duration_ms: Optional[int] = None
    current_failure_category: Optional[str] = None
    current_state_label: str
    safe_message: str


class RequestDetail(BaseModel):
    request_id: str
    title: str
    action_type: str
    specialist_agent: str
    target_stage: str
    status: str
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    approved_at: Optional[str] = None
    executed_at: Optional[str] = None
    failed_at: Optional[str] = None
    cancelled_at: Optional[str] = None
    stale_at: Optional[str] = None
    duration_ms: Optional[int] = None
    result_artifact_type: Optional[str] = None
    result_artifact_id: Optional[str] = None
    failure_category: Optional[str] = None
    safe_debug_summary: Optional[str] = None


class MetricsResponse(BaseModel):
    total_requests: int = 0
    total_events: int = 0
    success_count: int = 0
    failure_count: int = 0
    cancelled_count: int = 0
    stale_count: int = 0
    average_execution_duration_ms: int = 0
    median_execution_duration_ms: int = 0
    requests_by_action_type: dict = Field(default_factory=dict)
    requests_by_status: dict = Field(default_factory=dict)
    requests_by_specialist_agent: dict = Field(default_factory=dict)
    requests_by_stage: dict = Field(default_factory=dict)
    slowest_actions: list[dict] = Field(default_factory=list)
    most_common_failure_categories: dict = Field(default_factory=dict)
    approval_wait_time_ms_average: int = 0
    stale_rate: float = 0
    retry_count: int = 0
    agent_breakdown: list[dict] = Field(default_factory=list)
    action_breakdown: list[dict] = Field(default_factory=list)


class AgentBreakdown(BaseModel):
    specialist_agent: str
    request_count: int = 0
    success_count: int = 0
    failure_count: int = 0
    stale_count: int = 0
    average_duration_ms: int = 0
    most_common_failure_category: Optional[str] = None


class ActionBreakdown(BaseModel):
    action_type: str
    request_count: int = 0
    success_count: int = 0
    failure_count: int = 0
    average_duration_ms: int = 0


class ObservabilityResponse(BaseModel):
    summary: str
    project_id: str
    generated_at: str
    request_count: int = 0
    event_count: int = 0
    metrics: MetricsResponse = Field(default_factory=MetricsResponse)
    timeline: list[TimelineEntry] = Field(default_factory=list)
    requests: list[RequestDetail] = Field(default_factory=list)
    event_groups: list[EventGroup] = Field(default_factory=list)
    agent_breakdown: list[dict] = Field(default_factory=list)
    action_breakdown: list[dict] = Field(default_factory=list)
    safe_debug_notes: list[str] = Field(default_factory=list)


class EventListItem(BaseModel):
    event_id: str
    agent_execution_request_id: str
    event_type: str
    event_category: str
    event_status: str
    action_type: str
    specialist_agent: str
    target_stage: str
    message: str
    created_at: Optional[str] = None
    duration_ms: Optional[int] = None
    attempt_number: int = 1

    model_config = {"from_attributes": True}


class EventDetailResponse(BaseModel):
    event_id: str
    project_id: str
    agent_execution_request_id: str
    event_type: str
    event_category: str
    event_status: str
    action_type: str
    specialist_agent: str
    target_stage: str
    message: str
    safe_details: dict = Field(default_factory=dict)
    created_at: Optional[str] = None
    duration_ms: Optional[int] = None
    attempt_number: int = 1
    is_retriable: bool = False
