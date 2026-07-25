import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import AppLayout from "../components/AppLayout";
import { getDashboard, generateSnapshot, listSnapshots, getSnapshot, archiveSnapshot, exportDashboard, DashboardData, SnapshotItem, SnapshotFull } from "../api/operationsDashboard";

const HEALTH_BADGE: Record<string, string> = { healthy: "sf-badge-success", warning: "sf-badge-warning", blocked: "sf-badge-danger", needs_human_review: "sf-badge-warning", unknown: "sf-badge-neutral" };
const COMP_BADGE: Record<string, string> = { pass: "sf-badge-success", warning: "sf-badge-warning", blocked: "sf-badge-danger", needs_human_review: "sf-badge-warning", unknown: "sf-badge-neutral" };

export default function OperationsDashboardPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const { token, logout } = useAuth();
  const [data, setData] = useState<DashboardData | null>(null);
  const [snapshots, setSnapshots] = useState<SnapshotItem[]>([]);
  const [selected, setSelected] = useState<SnapshotFull | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [title, setTitle] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => { if (token && projectId) load(); }, [token, projectId]);

  function load() {
    if (!token || !projectId) return;
    setLoading(true);
    Promise.all([getDashboard(token, projectId).then(setData), listSnapshots(token, projectId).then(setSnapshots)])
      .catch((e) => { if (e?.status === 401) logout(); else setError(e?.message || "Failed"); })
      .finally(() => setLoading(false));
  }

  async function handleGenerate(e: React.FormEvent) {
    e.preventDefault();
    if (!token || !projectId || !title.trim()) return;
    setSubmitting(true); setError("");
    try { const s = await generateSnapshot(token, projectId, title.trim()); setSelected(s); setTitle(""); load(); } catch (err: unknown) { setError(err instanceof Error ? err.message : "Failed"); } finally { setSubmitting(false); }
  }

  async function handleArchive() { if (!token || !selected) return; try { setSelected(await archiveSnapshot(token, selected.id)); load(); } catch (err: unknown) { setError(err instanceof Error ? err.message : "Failed"); } }
  async function handleExport() { if (!token || !projectId) return; try { const d = await exportDashboard(token, projectId); const blob = new Blob([JSON.stringify(d, null, 2)], { type: "application/json" }); const url = URL.createObjectURL(blob); const a = document.createElement("a"); a.href = url; a.download = `secureflow-ops-${projectId}.json`; a.click(); } catch (err: unknown) { setError(err instanceof Error ? err.message : "Failed"); } }
  async function handleView(id: string) { if (!token) return; try { setSelected(await getSnapshot(token, id)); } catch {} }

  const stageLabel = (s: string) => s.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());

  if (loading) return <AppLayout><div className="sf-loading-page"><div className="sf-spinner" />Loading...</div></AppLayout>;

  return (
    <AppLayout breadcrumb="Operations Dashboard">
      <div className="sf-page-header"><h1>Operations Dashboard</h1><p className="sf-page-header-sub">End-to-end project health, compliance, and reporting.</p></div>
      {error && <div className="sf-alert sf-alert-danger">{error}</div>}

      {data && (<>
        {/* Health + Key Metrics */}
        <div className="sf-stats sf-mb-4">
          <div className="sf-stat-card"><div className="sf-stat-label">Health</div><div className="sf-stat-value"><span className={`sf-badge ${HEALTH_BADGE[data.health.status] || "sf-badge-neutral"}`}>{stageLabel(data.health.status)}</span></div><div className="sf-stat-sub">{data.health.reason_summary}</div></div>
          <div className="sf-stat-card"><div className="sf-stat-label">Completion</div><div className="sf-stat-value">{data.metrics.artifact_completion_percent}%</div></div>
          <div className="sf-stat-card"><div className="sf-stat-label">Approved</div><div className="sf-stat-value" style={{ color: "var(--sf-success)" }}>{data.metrics.total_approved_artifacts}</div></div>
          <div className="sf-stat-card"><div className="sf-stat-label">Blocked</div><div className="sf-stat-value" style={{ color: "var(--sf-danger)" }}>{data.metrics.total_blocked_items}</div></div>
          <div className="sf-stat-card"><div className="sf-stat-label">Pending</div><div className="sf-stat-value" style={{ color: "var(--sf-warning)" }}>{data.metrics.total_pending_approvals}</div></div>
          <div className="sf-stat-card"><div className="sf-stat-label">Compliance</div><div className="sf-stat-value"><span className={`sf-badge ${COMP_BADGE[data.compliance.overall_status] || "sf-badge-neutral"}`}>{stageLabel(data.compliance.overall_status)}</span></div></div>
        </div>

        {/* Compliance Table */}
        <div className="sf-card sf-mb-4"><div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Compliance Summary ({data.compliance.categories.length} categories)</h2></div><div className="sf-card-body" style={{ padding: 0 }}>
          <table className="sf-table"><thead><tr><th>Category</th><th>Status</th><th>Summary</th><th>Evidence</th></tr></thead><tbody>
            {data.compliance.categories.map((c, i) => <tr key={i}>
              <td style={{ fontWeight: 600 }}>{stageLabel(c.category)}</td>
              <td><span className={`sf-badge ${COMP_BADGE[c.status] || "sf-badge-neutral"}`}>{c.status}</span></td>
              <td style={{ fontSize: "0.85rem" }}>{c.reason_summary}</td>
              <td style={{ fontSize: "0.8rem", color: "var(--sf-text-muted)" }}>{c.evidence.join("; ")}</td>
            </tr>)}
          </tbody></table>
        </div></div>

        {/* Blocked Items */}
        {data.blocked_items.length > 0 && (
          <div className="sf-card sf-mb-4"><div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Blocked Items ({data.blocked_items.length})</h2></div><div className="sf-card-body" style={{ padding: 0 }}>
            <table className="sf-table"><thead><tr><th>Category</th><th>Item</th><th>Reason</th></tr></thead><tbody>
              {data.blocked_items.map((b, i) => <tr key={i}><td><span className="sf-badge sf-badge-danger">{b.category}</span></td><td>{stageLabel(b.title)}</td><td>{b.reason}</td></tr>)}
            </tbody></table>
          </div></div>
        )}

        {/* Actions */}
        <div className="sf-card sf-mb-4"><div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Generate Report Snapshot</h2></div><div className="sf-card-body">
          <form onSubmit={handleGenerate} className="sf-flex sf-gap-3 sf-items-center">
            <div className="sf-form-group" style={{ flex: 1, marginBottom: 0 }}><label htmlFor="snap-title" className="sf-label">Snapshot Title</label><input id="snap-title" className="sf-input" value={title} onChange={(e) => setTitle(e.target.value)} required placeholder="e.g. Weekly Status Report" /></div>
            <button type="submit" disabled={submitting} className="sf-btn sf-btn-primary">{submitting ? "Generating..." : "Generate"}</button>
            <button type="button" onClick={handleExport} className="sf-btn sf-btn-secondary">Export JSON</button>
          </form>
        </div></div>
      </>)}

      {/* Snapshot List */}
      <div className="sf-card sf-mb-4"><div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Report Snapshots ({snapshots.length})</h2></div><div className="sf-card-body" style={{ padding: snapshots.length ? 0 : undefined }}>
        {snapshots.length === 0 ? <div className="sf-empty"><div className="sf-empty-text">No snapshots yet.</div></div> : (
          <table className="sf-table sf-table-clickable"><thead><tr><th>Title</th><th>Status</th><th>Version</th><th>Created</th></tr></thead><tbody>
            {snapshots.map((s) => <tr key={s.id} onClick={() => handleView(s.id)} style={selected?.id === s.id ? { background: "var(--sf-primary-light)" } : {}}>
              <td style={{ fontWeight: 600 }}>{s.title}</td>
              <td><span className={`sf-badge ${s.status === "generated" ? "sf-badge-success" : "sf-badge-neutral"}`}>{s.status}</span></td>
              <td>{s.report_version}</td>
              <td style={{ fontSize: "0.8rem", color: "var(--sf-text-muted)" }}>{new Date(s.created_at).toLocaleString()}</td>
            </tr>)}
          </tbody></table>
        )}
      </div></div>

      {/* Snapshot Detail */}
      {selected && (
        <div className="sf-card sf-mb-4" style={{ borderColor: "var(--sf-primary)" }}><div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>{selected.title}</h2><span className={`sf-badge ${selected.status === "generated" ? "sf-badge-success" : "sf-badge-neutral"}`}>{selected.status}</span></div><div className="sf-card-body">
          <div className="sf-flex sf-gap-4 sf-mb-4" style={{ fontSize: "0.875rem" }}>
            <div><strong>Version:</strong> {selected.report_version}</div>
            <div><strong>Created:</strong> {new Date(selected.created_at).toLocaleString()}</div>
            {selected.archived_at && <div><strong>Archived:</strong> {new Date(selected.archived_at).toLocaleString()}</div>}
          </div>
          {selected.status === "generated" && <button onClick={handleArchive} className="sf-btn sf-btn-secondary">Archive Snapshot</button>}
        </div></div>
      )}
    </AppLayout>
  );
}
