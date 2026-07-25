import { apiFetch } from "./client";

export interface SecurityTestPlanListItem {
  id: string;
  project_id: string;
  code_review_id: string;
  test_plan_id: string;
  title: string;
  status: string;
  readiness_result: string | null;
  plan_gate_result: string | null;
  code_review_gate_result: string | null;
  diff_hash: string | null;
  created_at: string;
  updated_at: string;
}

export interface SecurityTestPlanDetail {
  id: string;
  project_id: string;
  planning_draft_id: string | null;
  design_artifact_id: string | null;
  security_review_id: string | null;
  development_plan_id: string;
  code_review_id: string;
  test_plan_id: string;
  title: string;
  status: string;
  readiness_result: string | null;
  plan_gate_result: string | null;
  code_review_gate_result: string | null;
  diff_hash: string | null;
  diff_summary: Record<string, unknown> | null;
  security_focus: Record<string, unknown> | null;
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

export function generateSecurityTestPlan(
  token: string,
  testPlanId: string,
  title: string,
  diffText: string
): Promise<SecurityTestPlanDetail> {
  return apiFetch(`/test-plans/${testPlanId}/security-test-plans/generate`, {
    method: "POST",
    body: { title, diff_text: diffText },
    token,
  });
}

export function listSecurityTestPlans(
  token: string,
  projectId: string
): Promise<SecurityTestPlanListItem[]> {
  return apiFetch(`/projects/${projectId}/security-test-plans`, { token });
}

export function getSecurityTestPlan(
  token: string,
  planId: string
): Promise<SecurityTestPlanDetail> {
  return apiFetch(`/security-test-plans/${planId}`, { token });
}

export function approveSecurityTestPlan(
  token: string,
  planId: string
): Promise<SecurityTestPlanDetail> {
  return apiFetch(`/security-test-plans/${planId}/approve`, {
    method: "POST",
    token,
  });
}

export function rejectSecurityTestPlan(
  token: string,
  planId: string
): Promise<SecurityTestPlanDetail> {
  return apiFetch(`/security-test-plans/${planId}/reject`, {
    method: "POST",
    token,
  });
}
