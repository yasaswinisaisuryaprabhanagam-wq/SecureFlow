import { apiFetch } from "./client";

export interface NextExecutableAction {
  is_executable: boolean;
  action_type: string | null;
  specialist_agent: string | null;
  target_stage: string | null;
  label: string | null;
  description: string | null;
  required_inputs: InputFieldDef[] | null;
  prerequisites: string[] | null;
  security_notes: string[] | null;
  navigation_guidance: string | null;
  current_stage: string;
  lifecycle_status: string;
  gate_result: string;
  completion_percent: number;
}

export interface InputFieldDef {
  name: string;
  label: string;
  field_type: string;
  required: boolean;
  max_length: number;
  options: string[];
  description: string;
}

export interface ExecutionRequestListItem {
  id: string;
  project_id: string;
  action_type: string;
  specialist_agent: string;
  target_stage: string;
  title: string;
  status: string;
  result_artifact_type: string | null;
  result_artifact_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface ExecutionRequestDetail {
  id: string;
  project_id: string;
  owner_id: string;
  source_snapshot_id: string | null;
  action_type: string;
  specialist_agent: string;
  target_stage: string;
  title: string;
  status: string;
  required_inputs_json: string | null;
  provided_inputs_json: string | null;
  sensitive_input_policy_json: string | null;
  prerequisite_summary_json: string | null;
  deterministic_state_json: string | null;
  stale_reason: string | null;
  result_artifact_type: string | null;
  result_artifact_id: string | null;
  result_summary_json: string | null;
  failure_reason: string | null;
  approved_by_user_id: string | null;
  rejected_by_user_id: string | null;
  executed_by_user_id: string | null;
  cancelled_by_user_id: string | null;
  created_at: string;
  updated_at: string;
  inputs_updated_at: string | null;
  approved_at: string | null;
  rejected_at: string | null;
  executing_at: string | null;
  executed_at: string | null;
  failed_at: string | null;
  cancelled_at: string | null;
  stale_at: string | null;
}

export function getNextExecutableAction(token: string, projectId: string): Promise<NextExecutableAction> {
  return apiFetch(`/projects/${projectId}/agent-execution/next`, { token });
}

export function proposeExecutionRequest(
  token: string, projectId: string, title: string, actionType: string, sourceSnapshotId?: string | null,
): Promise<ExecutionRequestDetail> {
  return apiFetch(`/projects/${projectId}/agent-execution/requests/propose`, {
    method: "POST",
    body: { title, action_type: actionType, source_snapshot_id: sourceSnapshotId || null },
    token,
  });
}

export function listExecutionRequests(token: string, projectId: string): Promise<ExecutionRequestListItem[]> {
  return apiFetch(`/projects/${projectId}/agent-execution/requests`, { token });
}

export function getExecutionRequest(token: string, requestId: string): Promise<ExecutionRequestDetail> {
  return apiFetch(`/agent-execution/requests/${requestId}`, { token });
}

export function updateExecutionInputs(
  token: string, requestId: string, inputs: Record<string, string>, runtimeInputSummary?: Record<string, unknown>,
): Promise<ExecutionRequestDetail> {
  return apiFetch(`/agent-execution/requests/${requestId}/inputs`, {
    method: "PATCH",
    body: { inputs, runtime_input_summary: runtimeInputSummary || null },
    token,
  });
}

export function approveExecutionRequest(token: string, requestId: string): Promise<ExecutionRequestDetail> {
  return apiFetch(`/agent-execution/requests/${requestId}/approve`, { method: "POST", token });
}

export function rejectExecutionRequest(token: string, requestId: string, reason?: string): Promise<ExecutionRequestDetail> {
  return apiFetch(`/agent-execution/requests/${requestId}/reject`, {
    method: "POST",
    body: { reason: reason || null },
    token,
  });
}

export function executeExecutionRequest(
  token: string, requestId: string, runtimeInputs?: Record<string, string>,
): Promise<ExecutionRequestDetail> {
  return apiFetch(`/agent-execution/requests/${requestId}/execute`, {
    method: "POST",
    body: { runtime_inputs: runtimeInputs || null },
    token,
  });
}

export function cancelExecutionRequest(token: string, requestId: string): Promise<ExecutionRequestDetail> {
  return apiFetch(`/agent-execution/requests/${requestId}/cancel`, { method: "POST", token });
}
