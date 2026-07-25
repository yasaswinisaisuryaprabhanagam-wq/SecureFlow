import { apiFetch } from "./client";

export interface PlanningDraftListItem {
  id: string;
  project_id: string;
  title: string;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface PlanningDraftDetail {
  id: string;
  project_id: string;
  title: string;
  status: string;
  output: PlanningOutput | null;
  error_message: string | null;
  llm_provider: string;
  llm_model: string;
  prompt_version: string;
  created_at: string;
  updated_at: string;
  approved_at: string | null;
  rejected_at: string | null;
}

export interface PlanningOutput {
  summary: string;
  goals: string[];
  non_goals: string[];
  personas: { name: string; description: string; primary_needs: string[] }[];
  assumptions: string[];
  risks: { risk: string; impact: string; mitigation: string }[];
  security_considerations: {
    sensitive_data: string[];
    roles: string[];
    authorization_boundaries: string[];
    abuse_cases: string[];
    audit_requirements: string[];
    privacy_concerns: string[];
    security_acceptance_criteria: string[];
  };
  epics: {
    title: string;
    description: string;
    stories: {
      title: string;
      user_story: string;
      acceptance_criteria: string[];
      security_requirements: { category: string; requirement: string }[];
      suggested_tasks: string[];
    }[];
  }[];
  open_questions: string[];
  design_handoff: {
    context: string;
    important_decisions_needed: string[];
    suggested_architecture_topics: string[];
    data_model_notes: string[];
    api_notes: string[];
    security_design_focus: string[];
  };
}

export interface GeneratePlanData {
  title: string;
  idea: string;
}

export function generatePlanningDraft(
  token: string,
  projectId: string,
  data: GeneratePlanData
): Promise<PlanningDraftDetail> {
  return apiFetch(`/projects/${projectId}/planning-drafts/generate`, {
    method: "POST",
    body: data,
    token,
  });
}

export function listPlanningDrafts(
  token: string,
  projectId: string
): Promise<PlanningDraftListItem[]> {
  return apiFetch(`/projects/${projectId}/planning-drafts`, { token });
}

export function getPlanningDraft(
  token: string,
  draftId: string
): Promise<PlanningDraftDetail> {
  return apiFetch(`/planning-drafts/${draftId}`, { token });
}

export function approveDraft(
  token: string,
  draftId: string
): Promise<PlanningDraftDetail> {
  return apiFetch(`/planning-drafts/${draftId}/approve`, { method: "POST", token });
}

export function rejectDraft(
  token: string,
  draftId: string
): Promise<PlanningDraftDetail> {
  return apiFetch(`/planning-drafts/${draftId}/reject`, { method: "POST", token });
}
