import { apiFetch } from "./client";

export interface PolicyPosture {
  project_id: string;
  owner_id: string;
  policy_version: string;
  total_decisions: number;
  recent_denials: number;
  recent_allows: number;
  recent_reviews: number;
  safe_summary: string;
}

export interface PolicyBlocker {
  code: string;
  message: string;
  category: string;
}

export interface PolicyWarning {
  code: string;
  message: string;
  category: string;
}

export interface PolicyEvalResult {
  summary: string;
  project_id: string;
  action_name: string;
  resource_type: string;
  resource_id: string | null;
  effect: string;
  decision_code: string;
  reason_summary: string;
  blockers: PolicyBlocker[];
  warnings: PolicyWarning[];
  safe_context: Record<string, boolean>;
  recommendations: string[];
  policy_version: string;
}

export interface PolicyDecisionItem {
  id: string;
  project_id: string;
  action_name: string;
  resource_type: string;
  resource_id: string | null;
  effect: string;
  decision_code: string;
  reason_summary: string;
  policy_version: string;
  created_at: string;
}

export interface PolicyDecisionFull {
  id: string;
  project_id: string;
  owner_id: string;
  actor_user_id: string;
  action_name: string;
  resource_type: string;
  resource_id: string | null;
  effect: string;
  decision_code: string;
  reason_summary: string;
  blockers_json: string | null;
  warnings_json: string | null;
  safe_context_json: string | null;
  policy_version: string;
  created_at: string;
  is_final: boolean;
}

export function getPolicyPosture(token: string, projectId: string): Promise<PolicyPosture> {
  return apiFetch(`/projects/${projectId}/policy`, { token });
}

export function evaluatePolicy(
  token: string, projectId: string,
  body: { action_name: string; resource_type: string; resource_id?: string | null; payload?: Record<string, string> },
): Promise<PolicyEvalResult> {
  return apiFetch(`/projects/${projectId}/policy/evaluate`, { method: "POST", body, token });
}

export function listPolicyDecisions(token: string, projectId: string, params?: Record<string, string>): Promise<PolicyDecisionItem[]> {
  const qs = params ? "?" + new URLSearchParams(params).toString() : "";
  return apiFetch(`/projects/${projectId}/policy/decisions${qs}`, { token });
}

export function getPolicyDecision(token: string, decisionId: string): Promise<PolicyDecisionFull> {
  return apiFetch(`/policy/decisions/${decisionId}`, { token });
}
