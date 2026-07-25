import { apiFetch } from "./client";

export interface DesignArtifactListItem {
  id: string;
  project_id: string;
  planning_draft_id: string;
  title: string;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface DesignArtifactDetail {
  id: string;
  project_id: string;
  planning_draft_id: string;
  title: string;
  status: string;
  output: Record<string, unknown> | null;
  error_message: string | null;
  llm_provider: string;
  llm_model: string;
  prompt_version: string;
  created_at: string;
  updated_at: string;
  approved_at: string | null;
  rejected_at: string | null;
}

export function generateDesignArtifact(
  token: string,
  draftId: string,
  title: string
): Promise<DesignArtifactDetail> {
  return apiFetch(`/planning-drafts/${draftId}/design-artifacts/generate`, {
    method: "POST",
    body: { title },
    token,
  });
}

export function listDesignArtifacts(
  token: string,
  projectId: string
): Promise<DesignArtifactListItem[]> {
  return apiFetch(`/projects/${projectId}/design-artifacts`, { token });
}

export function getDesignArtifact(
  token: string,
  artifactId: string
): Promise<DesignArtifactDetail> {
  return apiFetch(`/design-artifacts/${artifactId}`, { token });
}

export function approveDesignArtifact(
  token: string,
  artifactId: string
): Promise<DesignArtifactDetail> {
  return apiFetch(`/design-artifacts/${artifactId}/approve`, {
    method: "POST",
    token,
  });
}

export function rejectDesignArtifact(
  token: string,
  artifactId: string
): Promise<DesignArtifactDetail> {
  return apiFetch(`/design-artifacts/${artifactId}/reject`, {
    method: "POST",
    token,
  });
}
