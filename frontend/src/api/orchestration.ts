import { apiFetch } from "./client";

export interface OrchestrationSnapshotListItem {
  id: string;
  project_id: string;
  title: string;
  status: string;
  current_stage: string;
  lifecycle_status: string;
  gate_result: string;
  next_action_type: string | null;
  completion_percent: number;
  created_at: string;
  updated_at: string;
}

export interface OrchestrationSnapshotDetail {
  id: string;
  project_id: string;
  title: string;
  status: string;
  current_stage: string;
  lifecycle_status: string;
  gate_result: string;
  next_action_type: string | null;
  completion_percent: number;
  state_json: string | null;
  output_json: string | null;
  llm_provider: string;
  llm_model: string;
  prompt_version: string;
  error_message: string | null;
  created_at: string;
  updated_at: string;
  acknowledged_at: string | null;
  archived_at: string | null;
}

export interface OrchestrationState {
  current_stage: string;
  lifecycle_status: string;
  gate_result: string;
  next_action_type: string | null;
  completion_percent: number;
  stage_results: StageResult[];
  canonical_chain: Record<string, string | null>;
  next_recommended_action: ActionRec | null;
  available_actions: ActionRec[];
  blocked_actions: ActionRec[];
  security_summary: SecuritySummary;
}

export interface StageResult {
  stage: string;
  status: string;
  artifact_id: string | null;
  artifact_title: string | null;
  gate_result: string | null;
  readiness_result: string | null;
  created_at: string | null;
  updated_at: string | null;
  notes: string[];
}

export interface ActionRec {
  action_type: string;
  label: string;
  description: string;
  target_route: string;
  allowed: boolean;
  blocked_reason: string | null;
  required_artifacts: string[];
  security_notes: string[];
}

export interface SecuritySummary {
  security_gates_satisfied: string[];
  security_gates_pending: string[];
  security_blockers: string[];
  audit_notes: string[];
}

export function getOrchestrationState(
  token: string,
  projectId: string
): Promise<OrchestrationState> {
  return apiFetch(`/projects/${projectId}/orchestration/state`, { token });
}

export function generateOrchestrationSnapshot(
  token: string,
  projectId: string,
  title: string
): Promise<OrchestrationSnapshotDetail> {
  return apiFetch(`/projects/${projectId}/orchestration/snapshots/generate`, {
    method: "POST",
    body: { title },
    token,
  });
}

export function listOrchestrationSnapshots(
  token: string,
  projectId: string
): Promise<OrchestrationSnapshotListItem[]> {
  return apiFetch(`/projects/${projectId}/orchestration/snapshots`, { token });
}

export function getOrchestrationSnapshot(
  token: string,
  snapshotId: string
): Promise<OrchestrationSnapshotDetail> {
  return apiFetch(`/orchestration/snapshots/${snapshotId}`, { token });
}

export function acknowledgeOrchestrationSnapshot(
  token: string,
  snapshotId: string
): Promise<OrchestrationSnapshotDetail> {
  return apiFetch(`/orchestration/snapshots/${snapshotId}/acknowledge`, {
    method: "POST",
    token,
  });
}

export function archiveOrchestrationSnapshot(
  token: string,
  snapshotId: string
): Promise<OrchestrationSnapshotDetail> {
  return apiFetch(`/orchestration/snapshots/${snapshotId}/archive`, {
    method: "POST",
    token,
  });
}
