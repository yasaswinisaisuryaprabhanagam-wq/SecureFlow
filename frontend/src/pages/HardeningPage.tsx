import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import AppLayout from "../components/AppLayout";
import { getHardeningPosture, generateHardeningSnapshot, listHardeningSnapshots, getHardeningSnapshot, archiveHardeningSnapshot, exportHardeningReport, HardeningPosture, HardeningSnapshotItem, HardeningSnapshotFull } from "../api/hardening";

const STATUS_BADGE: Record<string, string> = { healthy: "sf-badge-success", pass: "sf-badge-success", warning: "sf-badge-warning", blocked: "sf-badge-danger", needs_human_review: "sf-badge-warning", unknown: "sf-badge-neutral", complete: "sf-badge-success", partial: "sf-badge-warning", missing: "sf-badge-danger" };

export default function HardeningPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const { token, logout } = useAuth();
  const [data, setData] = useState<HardeningPosture | null>(null);
  const [snapshots, setSnapshots] = useState<HardeningSnapshotItem[]>([]);
  const [selected, setSelected] = useState<HardeningSnapshotFull | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [title, setTitle] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => { if (token && projectId) load(); }, [token, projectId]);

  function load() {
    if (!token || !projectId) return;
    setLoading(true);
    Promise.all([getHardeningPosture(token, projectId).then(setData), listHardeningSnapshots(token, projectId).then(setSnapshots)])
      .catch((e) => { if (e?.status === 401) logout(); else setError(e?.message || "Failed"); })
      .finally(() => setLoading(false));
  }

  async function handleGenerate(e: React.FormEvent) {
    e.preventDefault();
    if (!token || !projectId || !title.trim()) return;
    setSubmitting(true); setError("");
    try { const s = await generateHardeningSnapshot(token, projectId, title.trim()); setSelected(s); setTitle(""); load(); } catch (err: unknown) { setError(err instanceof Error ? err.message : "Failed"); } finally { setSubmitting(false); }
  }

  async function handleArchive() { if (!token || !selected) return; try { setSelected(await archiveHardeningSnapshot(token, selected.id)); load(); } catch (err: unknown) { setError(err instanceof Error ? err.message : "Failed"); } }
  async function handleExport() { if (!token || !projectId) return; try { const d = await exportHardeningReport(token, projectId); const blob = new Blob([JSON.stringify(d, null, 2)], { type: "application/json" }); const url = URL.createObjectURL(blob); const a = document.createElement("a"); a.href = url; a.download = `secureflow-hardening-${projectId}.json`; a.click(); } catch (err: unknown) { setError(err instanceof Error ? err.message : "Failed"); } }
  async function handleView(id: string) { if (!token) return; try { setSelected(await getHardeningSnapshot(token, id)); } catch {} }

  const stageLabel = (s: string) => s.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());

  if (loading) return <AppLayout><div className="sf-loading-page"><div className="sf-spinner" />Loading...</div></AppLayout>;

  return (
    <AppLayout breadcrumb="Hardening">
      <div className="sf-page-header"><h1>Final Hardening</h1><p className="sf-page-header-sub">System integrity verification, regression coverage, and compliance checks.</p></div>
      {error && <div className="sf-alert sf-alert-danger">{error}</div>}

      {data && (<>
        <div className="sf-stats sf-mb-4">
          <div className="sf-stat-card"><div className="sf-stat-label">Overall</div><div className="sf-stat-value"><span className={`sf-badge ${STATUS_BADGE[data.overall_status] || "sf-badge-neutral"}`}>{stageLabel(data.overall_status)}</span></div></div>
          <div className="sf-stat-card"><div className="sf-stat-label">Regression</div><div className="sf-stat-value"><span className={`sf-badge ${STATUS_BADGE[data.regression.coverage_status] || "sf-badge-neutral"}`}>{data.regression.coverage_status}</span></div></div>
          <div className="sf-stat-card"><div className="sf-stat-label">Documentation</div><div className="sf-stat-value"><span className={`sf-badge ${STATUS_BADGE[data.documentation.status] || "sf-badge-neutral"}`}>{data.documentation.status}</span></div></div>
          <div className="sf-stat-card"><div className="sf-stat-label">Security</div><div className="sf-stat-value"><span className={`sf-badge ${STATUS_BADGE[data.security.status] || "sf-badge-neutral"}`}>{data.security.status}</span></div></div>
        </div>

        {/* Checks Table */}
        <div className="sf-card sf-mb-4"><div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Hardening Checks ({data.checks.length})</h2></div><div className="sf-card-body" style={{ padding: 0 }}>
          <table className="sf-table"><thead><tr><th>Category</th><th>Status</th><th>Summary</th><th>Evidence</th></tr></thead><tbody>
            {data.checks.map((c, i) => <tr key={i}>
              <td style={{ fontWeight: 600 }}>{stageLabel(c.category)}</td>
              <td><span className={`sf-badge ${STATUS_BADGE[c.status] || "sf-badge-neutral"}`}>{c.status}</span></td>
              <td style={{ fontSize: "0.85rem" }}>{c.reason_summary}</td>
              <td style={{ fontSize: "0.8rem", color: "var(--sf-text-muted)" }}>{c.evidence.join("; ")}</td>
            </tr>)}
          </tbody></table>
        </div></div>

        {/* Regression */}
        {data.regression.known_gaps.length > 0 && (
          <div className="sf-alert sf-alert-info sf-mb-4"><strong>Known Gaps:</strong><ul style={{ paddingLeft: 20, margin: "4px 0 0" }}>{data.regression.known_gaps.map((g, i) => <li key={i}>{g}</li>)}</ul></div>
        )}

        {/* Actions */}
        <div className="sf-card sf-mb-4"><div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Generate Hardening Report</h2></div><div className="sf-card-body">
          <form onSubmit={handleGenerate} className="sf-flex sf-gap-3 sf-items-center">
            <div className="sf-form-group" style={{ flex: 1, marginBottom: 0 }}><label htmlFor="hard-title" className="sf-label">Report Title</label><input id="hard-title" className="sf-input" value={title} onChange={(e) => setTitle(e.target.value)} required placeholder="e.g. Final Hardening Report" /></div>
            <button type="submit" disabled={submitting} className="sf-btn sf-btn-primary">{submitting ? "Generating..." : "Generate"}</button>
            <button type="button" onClick={handleExport} className="sf-btn sf-btn-secondary">Export JSON</button>
          </form>
        </div></div>
      </>)}

      {/* Snapshot List */}
      <div className="sf-card sf-mb-4"><div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Hardening Snapshots ({snapshots.length})</h2></div><div className="sf-card-body" style={{ padding: snapshots.length ? 0 : undefined }}>
        {snapshots.length === 0 ? <div className="sf-empty"><div className="sf-empty-text">No snapshots yet.</div></div> : (
          <table className="sf-table sf-table-clickable"><thead><tr><th>Title</th><th>Status</th><th>Version</th><th>Created</th></tr></thead><tbody>
            {snapshots.map((s) => <tr key={s.id} onClick={() => handleView(s.id)} style={selected?.id === s.id ? { background: "var(--sf-primary-light)" } : {}}>
              <td style={{ fontWeight: 600 }}>{s.title}</td>
              <td><span className={`sf-badge ${s.status === "generated" ? "sf-badge-success" : "sf-badge-neutral"}`}>{s.status}</span></td>
              <td>{s.version}</td>
              <td style={{ fontSize: "0.8rem", color: "var(--sf-text-muted)" }}>{new Date(s.created_at).toLocaleString()}</td>
            </tr>)}
          </tbody></table>
        )}
      </div></div>

      {selected && (
        <div className="sf-card sf-mb-4" style={{ borderColor: "var(--sf-primary)" }}><div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>{selected.title}</h2><span className={`sf-badge ${selected.status === "generated" ? "sf-badge-success" : "sf-badge-neutral"}`}>{selected.status}</span></div><div className="sf-card-body">
          <div className="sf-flex sf-gap-4 sf-mb-4" style={{ fontSize: "0.875rem" }}>
            <div><strong>Version:</strong> {selected.version}</div>
            <div><strong>Created:</strong> {new Date(selected.created_at).toLocaleString()}</div>
            {selected.archived_at && <div><strong>Archived:</strong> {new Date(selected.archived_at).toLocaleString()}</div>}
          </div>
          {selected.status === "generated" && <button onClick={handleArchive} className="sf-btn sf-btn-secondary">Archive</button>}
        </div></div>
      )}
    </AppLayout>
  );
}
