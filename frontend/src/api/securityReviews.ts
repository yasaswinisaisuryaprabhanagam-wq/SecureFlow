import { apiFetch } from "./client";

export interface SecurityReviewListItem {
  id: string;
  project_id: string;
  design_artifact_id: string;
  title: string;
  status: string;
  gate_result: string | null;
  overall_risk: string | null;
  created_at: string;
  updated_at: string;
}

export interface SecurityReviewDetail {
  id: string;
  project_id: string;
  design_artifact_id: string;
  planning_draft_id: string | null;
  title: string;
  status: string;
  gate_result: string | null;
  overall_risk: string | null;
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

export function generateSecurityReview(
  token: string,
  designArtifactId: string,
  title: string
): Promise<SecurityReviewDetail> {
  return apiFetch(`/design-artifacts/${designArtifactId}/security-reviews/generate`, {
    method: "POST",
    body: { title },
    token,
  });
}

export function listSecurityReviews(
  token: string,
  projectId: string
): Promise<SecurityReviewListItem[]> {
  return apiFetch(`/projects/${projectId}/security-reviews`, { token });
}

export function getSecurityReview(
  token: string,
  reviewId: string
): Promise<SecurityReviewDetail> {
  return apiFetch(`/security-reviews/${reviewId}`, { token });
}

export function approveSecurityReview(
  token: string,
  reviewId: string
): Promise<SecurityReviewDetail> {
  return apiFetch(`/security-reviews/${reviewId}/approve`, {
    method: "POST",
    token,
  });
}

export function rejectSecurityReview(
  token: string,
  reviewId: string
): Promise<SecurityReviewDetail> {
  return apiFetch(`/security-reviews/${reviewId}/reject`, {
    method: "POST",
    token,
  });
}
