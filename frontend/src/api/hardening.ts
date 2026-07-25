import { apiFetch } from "./client";

export interface HardeningPosture { project_id: string; overall_status: string; checks: { category: string; status: string; reason_summary: string; evidence: string[] }[]; regression: { coverage_status: string; backend_test_status: string; frontend_build_status: string; known_gaps: string[] }; documentation: { status: string; missing_items: string[] }; security: { status: string; missing_items: string[] }; safe_context: Record<string, boolean>; recommendations: string[]; safe_summary: string; }
export interface HardeningSnapshotItem { id: string; project_id: string; title: string; status: string; version: string; created_at: string; }
export interface HardeningSnapshotFull { id: string; project_id: string; owner_id: string; title: string; status: string; version: string; check_results_json: string | null; regression_results_json: string | null; doc_results_json: string | null; security_results_json: string | null; summary_json: string | null; created_at: string; updated_at: string; archived_at: string | null; }

export function getHardeningPosture(token: string, projectId: string): Promise<HardeningPosture> { return apiFetch(`/projects/${projectId}/hardening`, { token }); }
export function generateHardeningSnapshot(token: string, projectId: string, title: string): Promise<HardeningSnapshotFull> { return apiFetch(`/projects/${projectId}/hardening/generate`, { method: "POST", body: { title }, token }); }
export function listHardeningSnapshots(token: string, projectId: string): Promise<HardeningSnapshotItem[]> { return apiFetch(`/projects/${projectId}/hardening/snapshots`, { token }); }
export function getHardeningSnapshot(token: string, snapshotId: string): Promise<HardeningSnapshotFull> { return apiFetch(`/hardening/snapshots/${snapshotId}`, { token }); }
export function archiveHardeningSnapshot(token: string, snapshotId: string): Promise<HardeningSnapshotFull> { return apiFetch(`/hardening/snapshots/${snapshotId}/archive`, { method: "POST", token }); }
export function exportHardeningReport(token: string, projectId: string): Promise<HardeningPosture> { return apiFetch(`/projects/${projectId}/hardening/report`, { token }); }
