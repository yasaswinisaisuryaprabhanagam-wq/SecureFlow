import { apiFetch } from "./client";

export interface DashboardData { project_id: string; health: { status: string; reason_summary: string }; metrics: Record<string, number>; compliance: { categories: { category: string; status: string; reason_summary: string; evidence: string[] }[]; overall_status: string }; blocked_items: { category: string; title: string; reason: string; source_type: string; source_id: string | null }[]; safe_summary: string; }
export interface SnapshotItem { id: string; project_id: string; title: string; status: string; report_version: string; created_at: string; }
export interface SnapshotFull { id: string; project_id: string; owner_id: string; title: string; status: string; report_version: string; summary_json: string | null; metrics_json: string | null; compliance_json: string | null; health_json: string | null; blocked_items_json: string | null; created_at: string; updated_at: string; archived_at: string | null; }

export function getDashboard(token: string, projectId: string): Promise<DashboardData> { return apiFetch(`/projects/${projectId}/operations-dashboard`, { token }); }
export function generateSnapshot(token: string, projectId: string, title: string): Promise<SnapshotFull> { return apiFetch(`/projects/${projectId}/operations-dashboard/generate`, { method: "POST", body: { title }, token }); }
export function listSnapshots(token: string, projectId: string): Promise<SnapshotItem[]> { return apiFetch(`/projects/${projectId}/operations-dashboard/snapshots`, { token }); }
export function getSnapshot(token: string, snapshotId: string): Promise<SnapshotFull> { return apiFetch(`/operations-dashboard/snapshots/${snapshotId}`, { token }); }
export function archiveSnapshot(token: string, snapshotId: string): Promise<SnapshotFull> { return apiFetch(`/operations-dashboard/snapshots/${snapshotId}/archive`, { method: "POST", token }); }
export function exportDashboard(token: string, projectId: string): Promise<DashboardData> { return apiFetch(`/projects/${projectId}/operations-dashboard/export`, { token }); }
