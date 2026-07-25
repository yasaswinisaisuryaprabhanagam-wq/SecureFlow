import { apiFetch } from "./client";

export interface Project {
  id: string;
  name: string;
  description: string | null;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface CreateProjectData {
  name: string;
  description?: string;
}

export interface UpdateProjectData {
  name?: string;
  description?: string;
  status?: string;
}

export function listProjects(token: string): Promise<Project[]> {
  return apiFetch("/projects", { token });
}

export function getProject(token: string, id: string): Promise<Project> {
  return apiFetch(`/projects/${id}`, { token });
}

export function createProject(token: string, data: CreateProjectData): Promise<Project> {
  return apiFetch("/projects", { method: "POST", body: data, token });
}

export function updateProject(token: string, id: string, data: UpdateProjectData): Promise<Project> {
  return apiFetch(`/projects/${id}`, { method: "PATCH", body: data, token });
}

export function deleteProject(token: string, id: string): Promise<void> {
  return apiFetch(`/projects/${id}`, { method: "DELETE", token });
}
