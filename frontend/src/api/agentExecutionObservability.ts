import { apiFetch } from "./client";

export interface ObservabilityResponse {
  summary: string;
  project_id: string;
  generated_at: string;
  request_count: number;
  event_count: number;
  metrics: MetricsData;
  timeline: TimelineEntry[];
  requests: RequestDetailObs[];
  event_groups: EventGroup[];
  agent_breakdown: AgentBreakdown[];
  action_breakdown: ActionBreakdown[];
  safe_debug_notes: string[];
}

export interface MetricsData {
  total_requests: number;
  total_events: number;
  success_count: number;
  failure_count: number;
  cancelled_count: number;
  stale_count: number;
  average_execution_duration_ms: number;
  median_execution_duration_ms: number;
  stale_rate: number;
  retry_count: number;
  requests_by_action_type: Record<string, number>;
  requests_by_status: Record<string, number>;
}

export interface TimelineEntry {
  request_id: string;
  title: string;
  action_type: string;
  specialist_agent: string;
  target_stage: string;
  status: string;
  created_at: string | null;
  updated_at: string | null;
  duration_ms: number | null;
  current_failure_category: string | null;
  current_state_label: string;
  safe_message: string;
}

export interface RequestDetailObs {
  request_id: string;
  title: string;
  action_type: string;
  specialist_agent: string;
  status: string;
  duration_ms: number | null;
  result_artifact_type: string | null;
  result_artifact_id: string | null;
  failure_category: string | null;
  safe_debug_summary: string | null;
  created_at: string | null;
  executed_at: string | null;
  failed_at: string | null;
}

export interface EventGroup {
  request_id: string;
  events: EventItem[];
}

export interface EventItem {
  event_id: string;
  event_type: string;
  event_category: string;
  event_status: string;
  message: string;
  created_at: string | null;
  duration_ms: number | null;
  attempt_number: number;
  safe_details: Record<string, unknown>;
}

export interface AgentBreakdown {
  specialist_agent: string;
  request_count: number;
  success_count: number;
  failure_count: number;
  stale_count: number;
  average_duration_ms: number;
  most_common_failure_category: string | null;
}

export interface ActionBreakdown {
  action_type: string;
  request_count: number;
  success_count: number;
  failure_count: number;
  average_duration_ms: number;
}

export interface EventListItem {
  event_id: string;
  agent_execution_request_id: string;
  event_type: string;
  event_category: string;
  event_status: string;
  action_type: string;
  specialist_agent: string;
  target_stage: string;
  message: string;
  created_at: string | null;
  duration_ms: number | null;
  attempt_number: number;
}

export interface EventDetailResp {
  event_id: string;
  project_id: string;
  agent_execution_request_id: string;
  event_type: string;
  event_category: string;
  event_status: string;
  action_type: string;
  specialist_agent: string;
  target_stage: string;
  message: string;
  safe_details: Record<string, unknown>;
  created_at: string | null;
  duration_ms: number | null;
  attempt_number: number;
  is_retriable: boolean;
}

export function getObservability(token: string, projectId: string): Promise<ObservabilityResponse> {
  return apiFetch(`/projects/${projectId}/agent-execution/observability`, { token });
}

export function getRequestTimeline(token: string, projectId: string, requestId: string): Promise<{ request: RequestDetailObs; events: EventGroup }> {
  return apiFetch(`/projects/${projectId}/agent-execution/requests/${requestId}/timeline`, { token });
}

export function listEvents(token: string, projectId: string, params?: Record<string, string>): Promise<EventListItem[]> {
  const qs = params ? "?" + new URLSearchParams(params).toString() : "";
  return apiFetch(`/projects/${projectId}/agent-execution/events${qs}`, { token });
}

export function getEventDetail(token: string, eventId: string): Promise<EventDetailResp> {
  return apiFetch(`/agent-execution/events/${eventId}`, { token });
}

export function getMetrics(token: string, projectId: string): Promise<MetricsData> {
  return apiFetch(`/projects/${projectId}/agent-execution/metrics`, { token });
}
