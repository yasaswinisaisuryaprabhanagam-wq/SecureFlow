import { apiFetch } from "./client";

export interface DeploymentReadinessListItem {
  id: string;
  project_id: string;
  security_test_plan_id: string;
  title: string;
  target_environment: string | null;
  status: string;
  readiness_result: string | null;
  deployment_gate_result: string | null;
  code_review_gate_result: string | null;
  security_test_plan_gate_result: string | null;
  diff_hash: string | null;
  created_at: string;
  updated_at: string;
}

export interface DeploymentReadinessDetail {
  id: string;
  project_id: string;
  planning_draft_id: string | null;
  design_artifact_id: string | null;
  security_review_id: string | null;
  development_plan_id: string;
  code_review_id: string;
  test_plan_id: string;
  security_test_plan_id: string;
  title: string;
  target_environment: string | null;
  status: string;
  readiness_result: string | null;
  deployment_gate_result: string | null;
  code_review_gate_result: string | null;
  security_test_plan_gate_result: string | null;
  diff_hash: string | null;
  diff_summary: Record<string, unknown> | null;
  deployment_focus: Record<string, unknown> | null;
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

export function generateDeploymentReadiness(
  token: string,
  securityTestPlanId: string,
  title: string,
  targetEnvironment: string,
  releaseNotes: string,
  diffText: string
): Promise<DeploymentReadinessDetail> {
  return apiFetch(`/security-test-plans/${securityTestPlanId}/deployment-readiness/generate`, {
    method: "POST",
    body: { title, target_environment: targetEnvironment, release_notes: releaseNotes, diff_text: diffText },
    token,
  });
}

export function listDeploymentReadiness(
  token: string,
  projectId: string
): Promise<DeploymentReadinessListItem[]> {
  return apiFetch(`/projects/${projectId}/deployment-readiness`, { token });
}

export function getDeploymentReadiness(
  token: string,
  artifactId: string
): Promise<DeploymentReadinessDetail> {
  return apiFetch(`/deployment-readiness/${artifactId}`, { token });
}

export function approveDeploymentReadiness(
  token: string,
  artifactId: string
): Promise<DeploymentReadinessDetail> {
  return apiFetch(`/deployment-readiness/${artifactId}/approve`, {
    method: "POST",
    token,
  });
}

export function rejectDeploymentReadiness(
  token: string,
  artifactId: string
): Promise<DeploymentReadinessDetail> {
  return apiFetch(`/deployment-readiness/${artifactId}/reject`, {
    method: "POST",
    token,
  });
}
