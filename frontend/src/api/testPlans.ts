import { apiFetch } from "./client";

export interface TestPlanListItem {
  id: string;
  project_id: string;
  code_review_id: string;
  development_plan_id: string;
  title: string;
  status: string;
  readiness_result: string | null;
  code_review_gate_result: string | null;
  diff_hash: string | null;
  created_at: string;
  updated_at: string;
}

export interface TestPlanDetail {
  id: string;
  project_id: string;
  code_review_id: string;
  development_plan_id: string;
  planning_draft_id: string | null;
  design_artifact_id: string | null;
  security_review_id: string | null;
  title: string;
  status: string;
  readiness_result: string | null;
  code_review_gate_result: string | null;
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

export function generateTestPlan(
  token: string,
  reviewId: string,
  title: string,
  diffText: string
): Promise<TestPlanDetail> {
  return apiFetch(`/code-reviews/${reviewId}/test-plans/generate`, {
    method: "POST",
    body: { title, diff_text: diffText },
    token,
  });
}

export function listTestPlans(
  token: string,
  projectId: string
): Promise<TestPlanListItem[]> {
  return apiFetch(`/projects/${projectId}/test-plans`, { token });
}

export function getTestPlan(
  token: string,
  planId: string
): Promise<TestPlanDetail> {
  return apiFetch(`/test-plans/${planId}`, { token });
}

export function approveTestPlan(
  token: string,
  planId: string
): Promise<TestPlanDetail> {
  return apiFetch(`/test-plans/${planId}/approve`, {
    method: "POST",
    token,
  });
}

export function rejectTestPlan(
  token: string,
  planId: string
): Promise<TestPlanDetail> {
  return apiFetch(`/test-plans/${planId}/reject`, {
    method: "POST",
    token,
  });
}
