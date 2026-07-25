import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import AppLayout from "../components/AppLayout";
import { getDeploymentPosture, proposeDeployment, listDeploymentProposals, getDeploymentProposal, approveDeployment, rejectDeployment, queueDeployment, executeDeployment, cancelDeployment, getDeploymentHistory, DeploymentPosture, DeploymentProposalItem, DeploymentProposalFull, DeploymentHistoryEntry } from "../api/deploymentExecution";

const ELIG_BADGE: Record<string, string> = { eligible: "sf-badge-success", ineligible: "sf-badge-danger", needs_human_review: "sf-badge-warning" };
const STATUS_BADGE: Record<string, string> = { proposed: "sf-badge-primary", ready_for_approval: "sf-badge-success", approved: "sf-badge-success", rejected: "sf-badge-danger", queued: "sf-badge-primary", executing: "sf-badge-warning", completed: "sf-badge-success", failed: "sf-badge-danger", cancelled: "sf-badge-neutral" };

export default function DeploymentExecutionPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const { token, logout } = useAuth();
  const [posture, setPosture] = useState<DeploymentPosture | null>(null);
  const [proposals, setProposals] = useState<DeploymentProposalItem[]>([]);
  const [selected, setSelected] = useState<DeploymentProposalFull | null>(null);
  const [history, setHistory] = useState<DeploymentHistoryEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [title, setTitle] = useState("");
  const [version, setVersion] = useState("1.0.0");
  const [env, setEnv] = useState("staging");
  const [notes, setNotes] = useState("");
  const [rejectReason, setRejectReason] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => { if (token && projectId) load(); }, [token, projectId]);

  function load() {
    if (!token || !projectId) return;
    setLoading(true);
    Promise.all([
      getDeploymentPosture(token, projectId).then(setPosture),
      listDeploymentProposals(token, projectId).then(setProposals),
      getDeploymentHistory(token, projectId).then(setHistory),
    ]).catch((e) => { if (e?.status === 401) logout(); else setError(e?.message || "Failed"); }).finally(() => setLoading(false));
  }

  async function handlePropose(e: React.FormEvent) {
    e.preventDefault();
    if (!token || !projectId || !title.trim()) return;
    setSubmitting(true); setError("");
    try { const p = await proposeDeployment(token, projectId, { title: title.trim(), target_environment: env, release_version: version, release_notes: notes || undefined }); setSelected(p); setTitle(""); load(); } catch (err: unknown) { setError(err instanceof Error ? err.message : "Failed"); } finally { setSubmitting(false); }
  }

  async function handleApprove() { if (!token || !selected) return; try { setSelected(await approveDeployment(token, selected.id)); load(); } catch (err: unknown) { setError(err instanceof Error ? err.message : "Failed"); } }
  async function handleReject() { if (!token || !selected) return; try { setSelected(await rejectDeployment(token, selected.id, rejectReason)); setRejectReason(""); load(); } catch (err: unknown) { setError(err instanceof Error ? err.message : "Failed"); } }
  async function handleQueue() { if (!token || !selected) return; try { setSelected(await queueDeployment(token, selected.id)); load(); } catch (err: unknown) { setError(err instanceof Error ? err.message : "Failed"); } }
  async function handleExecute() { if (!token || !selected) return; try { setSelected(await executeDeployment(token, selected.id)); load(); } catch (err: unknown) { setError(err instanceof Error ? err.message : "Failed"); } }
  async function handleCancel() { if (!token || !selected) return; try { setSelected(await cancelDeployment(token, selected.id)); load(); } catch (err: unknown) { setError(err instanceof Error ? err.message : "Failed"); } }
  async function handleView(id: string) { if (!token) return; try { setSelected(await getDeploymentProposal(token, id)); } catch {} }

  const stageLabel = (s: string) => s.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());

  if (loading) return <AppLayout><div className="sf-loading-page"><div className="sf-spinner" />Loading...</div></AppLayout>;

  return (
    <AppLayout breadcrumb="Deployment Execution">
      <div className="sf-page-header"><h1>Deployment Execution Governance</h1><p className="sf-page-header-sub">Controlled deployment execution with approval, queue, and audit trail.</p></div>
      {error && <div className="sf-alert sf-alert-danger">{error}</div>}

      {posture && (
        <div className="sf-stats sf-mb-4">
          <div className="sf-stat-card"><div className="sf-stat-label">Eligibility</div><div className="sf-stat-value"><span className={`sf-badge ${ELIG_BADGE[posture.eligibility_status] || "sf-badge-neutral"}`}>{stageLabel(posture.eligibility_status)}</span></div></div>
          <div className="sf-stat-card"><div className="sf-stat-label">Proposals</div><div className="sf-stat-value">{posture.total_proposals}</div></div>
          <div className="sf-stat-card"><div className="sf-stat-label">Completed</div><div className="sf-stat-value" style={{ color: "var(--sf-success)" }}>{posture.completed_count}</div></div>
          <div className="sf-stat-card"><div className="sf-stat-label">Failed</div><div className="sf-stat-value" style={{ color: "var(--sf-danger)" }}>{posture.failed_count}</div></div>
        </div>
      )}

      {posture && posture.blockers.length > 0 && (
        <div className="sf-card sf-mb-4"><div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Blockers ({posture.blockers.length})</h2></div><div className="sf-card-body" style={{ padding: 0 }}>
          <table className="sf-table"><thead><tr><th>Code</th><th>Category</th><th>Message</th></tr></thead><tbody>
            {posture.blockers.map((b, i) => <tr key={i}><td><span className="sf-badge sf-badge-danger">{b.code}</span></td><td><span className="sf-badge sf-badge-neutral">{b.category}</span></td><td>{b.message}</td></tr>)}
          </tbody></table>
        </div></div>
      )}

      <div className="sf-card sf-mb-4"><div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Propose Deployment</h2></div><div className="sf-card-body">
        <form onSubmit={handlePropose}>
          <div className="sf-flex sf-gap-3" style={{ flexWrap: "wrap" }}>
            <div className="sf-form-group" style={{ flex: 2, minWidth: 200 }}><label htmlFor="dep-title" className="sf-label">Title</label><input id="dep-title" className="sf-input" value={title} onChange={(e) => setTitle(e.target.value)} required placeholder="e.g. Production Deployment v1.0" /></div>
            <div className="sf-form-group" style={{ flex: 1, minWidth: 120 }}><label htmlFor="dep-version" className="sf-label">Version</label><input id="dep-version" className="sf-input" value={version} onChange={(e) => setVersion(e.target.value)} required /></div>
            <div className="sf-form-group" style={{ flex: 1, minWidth: 120 }}><label htmlFor="dep-env" className="sf-label">Environment</label><select id="dep-env" className="sf-select" value={env} onChange={(e) => setEnv(e.target.value)}><option value="local">Local</option><option value="development">Development</option><option value="staging">Staging</option><option value="production">Production</option></select></div>
          </div>
          <div className="sf-form-group"><label htmlFor="dep-notes" className="sf-label">Notes (optional)</label><textarea id="dep-notes" className="sf-textarea" rows={2} value={notes} onChange={(e) => setNotes(e.target.value)} /></div>
          <button type="submit" disabled={submitting} className="sf-btn sf-btn-primary">{submitting ? "Creating..." : "Create Proposal"}</button>
        </form>
      </div></div>

      <div className="sf-card sf-mb-4"><div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Proposals ({proposals.length})</h2></div><div className="sf-card-body" style={{ padding: proposals.length ? 0 : undefined }}>
        {proposals.length === 0 ? <div className="sf-empty"><div className="sf-empty-text">No deployment proposals yet.</div></div> : (
          <table className="sf-table sf-table-clickable"><thead><tr><th>Title</th><th>Version</th><th>Environment</th><th>Status</th><th>Eligibility</th><th>Created</th></tr></thead><tbody>
            {proposals.map((p) => <tr key={p.id} onClick={() => handleView(p.id)} style={selected?.id === p.id ? { background: "var(--sf-primary-light)" } : {}}>
              <td style={{ fontWeight: 600 }}>{p.title}</td><td>{p.release_version}</td><td>{p.target_environment}</td>
              <td><span className={`sf-badge ${STATUS_BADGE[p.status] || "sf-badge-neutral"}`}>{p.status}</span></td>
              <td><span className={`sf-badge ${ELIG_BADGE[p.eligibility_status] || "sf-badge-neutral"}`}>{p.eligibility_status}</span></td>
              <td style={{ fontSize: "0.8rem", color: "var(--sf-text-muted)" }}>{new Date(p.created_at).toLocaleString()}</td>
            </tr>)}
          </tbody></table>
        )}
      </div></div>

      {selected && (
        <div className="sf-card sf-mb-4" style={{ borderColor: "var(--sf-primary)" }}><div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>{selected.title}</h2><span className={`sf-badge ${STATUS_BADGE[selected.status] || "sf-badge-neutral"}`}>{selected.status}</span></div><div className="sf-card-body">
          <div className="sf-flex sf-gap-4 sf-mb-4" style={{ flexWrap: "wrap", fontSize: "0.875rem" }}>
            <div><strong>Version:</strong> {selected.release_version}</div>
            <div><strong>Environment:</strong> {selected.target_environment}</div>
            <div><strong>Mode:</strong> {selected.execution_mode}</div>
            <div><strong>Eligibility:</strong> <span className={`sf-badge ${ELIG_BADGE[selected.eligibility_status] || "sf-badge-neutral"}`}>{selected.eligibility_status}</span></div>
          </div>
          {selected.rejection_reason && <div className="sf-alert sf-alert-danger">Rejection: {selected.rejection_reason}</div>}
          {selected.failure_reason && <div className="sf-alert sf-alert-danger">Failure: {selected.failure_reason}</div>}

          <div className="sf-flex sf-gap-2 sf-mt-4" style={{ flexWrap: "wrap", alignItems: "flex-end" }}>
            {(selected.status === "proposed" || selected.status === "ready_for_approval") && selected.eligibility_status === "eligible" && <button onClick={handleApprove} className="sf-btn sf-btn-success">Approve</button>}
            {selected.status === "approved" && <button onClick={handleQueue} className="sf-btn sf-btn-primary">Queue</button>}
            {(selected.status === "queued" || selected.status === "approved") && <button onClick={handleExecute} className="sf-btn sf-btn-primary">Execute</button>}
            {!["completed", "failed", "cancelled", "rejected"].includes(selected.status) && (
              <><input value={rejectReason} onChange={(e) => setRejectReason(e.target.value)} className="sf-input" style={{ width: 180 }} placeholder="Reason..." />
              <button onClick={handleReject} className="sf-btn sf-btn-danger">Reject</button>
              <button onClick={handleCancel} className="sf-btn sf-btn-secondary">Cancel</button></>
            )}
          </div>
          {selected.completed_at && <p className="sf-mt-2" style={{ fontSize: "0.8rem", color: "var(--sf-success)" }}>Completed: {new Date(selected.completed_at).toLocaleString()}</p>}
        </div></div>
      )}

      {history.length > 0 && (
        <div className="sf-card"><div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Deployment History ({history.length})</h2></div><div className="sf-card-body" style={{ padding: 0 }}>
          <table className="sf-table"><thead><tr><th>Event</th><th>Message</th><th>Time</th></tr></thead><tbody>
            {history.map((h) => <tr key={h.id}><td><span className="sf-badge sf-badge-primary">{h.event_type}</span></td><td style={{ fontSize: "0.85rem" }}>{h.message}</td><td style={{ fontSize: "0.8rem", color: "var(--sf-text-muted)", whiteSpace: "nowrap" }}>{new Date(h.created_at).toLocaleString()}</td></tr>)}
          </tbody></table>
        </div></div>
      )}
    </AppLayout>
  );
}
