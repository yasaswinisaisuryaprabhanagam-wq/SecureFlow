import { apiFetch } from "./client";

export interface DevelopmentPlanListItem {
  id: string;
  project_id: string;
  security_review_id: string;
  title: string;
  status: string;
  readiness_result: string | null;
  security_gate_result: string | null;
  created_at: string;
  updated_at: string;
}

export interface DevelopmentPlanDetail {
  id: string;
  project_id: string;
  planning_draft_id: string;
  design_artifact_id: string;
  security_review_id: string;
  title: string;
  status: string;
  readiness_result: string | null;
  security_gate_result: string | null;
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

export function generateDevelopmentPlan(
  token: string,
  reviewId: string,
  title: string
): Promise<DevelopmentPlanDetail> {
  return apiFetch(`/security-reviews/${reviewId}/development-plans/generate`, {
    method: "POST",
    body: { title },
    token,
  });
}

export function listDevelopmentPlans(
  token: string,
  projectId: string
): Promise<DevelopmentPlanListItem[]> {
  return apiFetch(`/projects/${projectId}/development-plans`, { token });
}

export function getDevelopmentPlan(
  token: string,
  planId: string
): Promise<DevelopmentPlanDetail> {
  return apiFetch(`/development-plans/${planId}`, { token });
}

export function approveDevelopmentPlan(
  token: string,
  planId: string
): Promise<DevelopmentPlanDetail> {
  return apiFetch(`/development-plans/${planId}/approve`, {
    method: "POST",
    token,
  });
}

export function rejectDevelopmentPlan(
  token: string,
  planId: string
): Promise<DevelopmentPlanDetail> {
  return apiFetch(`/development-plans/${planId}/reject`, {
    method: "POST",
    token,
  });
}
