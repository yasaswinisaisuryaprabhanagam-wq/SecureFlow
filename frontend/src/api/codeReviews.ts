import { apiFetch } from "./client";

export interface CodeReviewListItem {
  id: string;
  project_id: string;
  development_plan_id: string;
  title: string;
  status: string;
  gate_result: string | null;
  max_severity: string | null;
  diff_hash: string | null;
  created_at: string;
  updated_at: string;
}

export interface CodeReviewDetail {
  id: string;
  project_id: string;
  development_plan_id: string;
  planning_draft_id: string | null;
  design_artifact_id: string | null;
  security_review_id: string | null;
  title: string;
  status: string;
  gate_result: string | null;
  max_severity: string | null;
  diff_hash: string | null;
  diff_summary: Record<string, unknown> | null;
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

export function generateCodeReview(
  token: string,
  planId: string,
  title: string,
  diffText: string
): Promise<CodeReviewDetail> {
  return apiFetch(`/development-plans/${planId}/code-reviews/generate`, {
    method: "POST",
    body: { title, diff_text: diffText },
    token,
  });
}

export function listCodeReviews(
  token: string,
  projectId: string
): Promise<CodeReviewListItem[]> {
  return apiFetch(`/projects/${projectId}/code-reviews`, { token });
}

export function getCodeReview(
  token: string,
  reviewId: string
): Promise<CodeReviewDetail> {
  return apiFetch(`/code-reviews/${reviewId}`, { token });
}

export function approveCodeReview(
  token: string,
  reviewId: string
): Promise<CodeReviewDetail> {
  return apiFetch(`/code-reviews/${reviewId}/approve`, {
    method: "POST",
    token,
  });
}

export function rejectCodeReview(
  token: string,
  reviewId: string
): Promise<CodeReviewDetail> {
  return apiFetch(`/code-reviews/${reviewId}/reject`, {
    method: "POST",
    token,
  });
}
