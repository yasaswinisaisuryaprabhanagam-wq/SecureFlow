import { apiFetch } from "./client";

export interface WorkItem {
  id: string;
  project_id: string;
  parent_id: string | null;
  item_type: string;
  title: string;
  description: string | null;
  status: string;
  priority: string;
  created_at: string;
  updated_at: string;
}

export interface CreateWorkItemData {
  item_type: string;
  title: string;
  description?: string;
  status?: string;
  priority?: string;
  parent_id?: string | null;
}

export interface AcceptanceCriterion {
  id: string;
  work_item_id: string;
  text: string;
  is_completed: boolean;
  created_at: string;
  updated_at: string;
}

export interface SecurityRequirement {
  id: string;
  work_item_id: string;
  category: string;
  requirement: string;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface AuditEntry {
  id: string;
  entity_type: string;
  entity_id: string;
  action: string;
  metadata_json: string | null;
  created_at: string;
}

export function listWorkItems(token: string, projectId: string): Promise<WorkItem[]> {
  return apiFetch(`/projects/${projectId}/work-items`, { token });
}

export function createWorkItem(token: string, projectId: string, data: CreateWorkItemData): Promise<WorkItem> {
  return apiFetch(`/projects/${projectId}/work-items`, { method: "POST", body: data, token });
}

export function updateWorkItem(token: string, id: string, data: Partial<CreateWorkItemData>): Promise<WorkItem> {
  return apiFetch(`/work-items/${id}`, { method: "PATCH", body: data, token });
}

export function deleteWorkItem(token: string, id: string): Promise<void> {
  return apiFetch(`/work-items/${id}`, { method: "DELETE", token });
}

export function listAcceptanceCriteria(token: string, workItemId: string): Promise<AcceptanceCriterion[]> {
  return apiFetch(`/work-items/${workItemId}/acceptance-criteria`, { token });
}

export function createAcceptanceCriterion(token: string, workItemId: string, text: string): Promise<AcceptanceCriterion> {
  return apiFetch(`/work-items/${workItemId}/acceptance-criteria`, { method: "POST", body: { text }, token });
}

export function deleteAcceptanceCriterion(token: string, id: string): Promise<void> {
  return apiFetch(`/acceptance-criteria/${id}`, { method: "DELETE", token });
}

export function listSecurityRequirements(token: string, workItemId: string): Promise<SecurityRequirement[]> {
  return apiFetch(`/work-items/${workItemId}/security-requirements`, { token });
}

export function createSecurityRequirement(
  token: string,
  workItemId: string,
  data: { category: string; requirement: string; status?: string }
): Promise<SecurityRequirement> {
  return apiFetch(`/work-items/${workItemId}/security-requirements`, { method: "POST", body: data, token });
}

export function deleteSecurityRequirement(token: string, id: string): Promise<void> {
  return apiFetch(`/security-requirements/${id}`, { method: "DELETE", token });
}

export function getAuditLog(token: string, projectId: string): Promise<AuditEntry[]> {
  return apiFetch(`/projects/${projectId}/audit`, { token });
}
