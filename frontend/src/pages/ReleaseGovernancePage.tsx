import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import AppLayout from "../components/AppLayout";
import { getReleasePosture, proposeRelease, listReleaseProposals, getReleaseProposal, approveRelease, rejectRelease, acknowledgeRelease, getReleaseHistory, ReleasePosture, ReleaseProposalItem, ReleaseProposalFull, ReleaseHistoryEntry } from "../api/releaseGovernance";

const ELIG_BADGE: Record<string, string> = { eligible: "sf-badge-success", ineligible: "sf-badge-danger", needs_human_review: "sf-badge-warning" };
const STATUS_BADGE: Record<string, string> = { proposed: "sf-badge-primary", ready_for_approval: "sf-badge-success", approved: "sf-badge-success", rejected: "sf-badge-danger", acknowledged: "sf-badge-success", blocked: "sf-badge-danger" };

export default function ReleaseGovernancePage() {
  const { projectId } = useParams<{ projectId: string }>();
  const { token, logout } = useAuth();
  const [posture, setPosture] = useState<ReleasePosture | null>(null);
  const [proposals, setProposals] = useState<ReleaseProposalItem[]>([]);
  const [selected, setSelected] = useState<ReleaseProposalFull | null>(null);
  const [history, setHistory] = useState<ReleaseHistoryEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [title, setTitle] = useState("");
  const [version, setVersion] = useState("1.0.0");
  const [env, setEnv] = useState("staging");
  const [notes, setNotes] = useState("");
  const [rejectReason, setRejectReason] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => { if (token && projectId) { load(); } }, [token, projectId]);

  function load() {
    if (!token || !projectId) return;
    setLoading(true);
    Promise.all([
      getReleasePosture(token, projectId).then(setPosture),
      listReleaseProposals(token, projectId).then(setProposals),
      getReleaseHistory(token, projectId).then(setHistory),
    ]).catch((e) => { if (e?.status === 401) logout(); else setError(e?.message || "Failed to load"); }).finally(() => setLoading(false));
  }

  async function handlePropose(e: React.FormEvent) {
    e.preventDefault();
    if (!token || !projectId || !title.trim()) return;
    setSubmitting(true); setError("");
    try {
      const p = await proposeRelease(token, projectId, { title: title.trim(), target_environment: env, release_version: version, release_notes: notes || undefined });
      setSelected(p); setTitle(""); load();
    } catch (err: unknown) { setError(err instanceof Error ? err.message : "Failed"); } finally { setSubmitting(false); }
  }

  async function handleApprove() { if (!token || !selected) return; try { const p = await approveRelease(token, selected.id); setSelected(p); load(); } catch (err: unknown) { setError(err instanceof Error ? err.message : "Failed"); } }
  async function handleReject() { if (!token || !selected) return; try { const p = await rejectRelease(token, selected.id, rejectReason); setSelected(p); setRejectReason(""); load(); } catch (err: unknown) { setError(err instanceof Error ? err.message : "Failed"); } }
  async function handleAcknowledge() { if (!token || !selected) return; try { const p = await acknowledgeRelease(token, selected.id); setSelected(p); load(); } catch (err: unknown) { setError(err instanceof Error ? err.message : "Failed"); } }
  async function handleView(id: string) { if (!token) return; try { setSelected(await getReleaseProposal(token, id)); } catch {} }

  const stageLabel = (s: string) => s.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());

  if (loading) return <AppLayout><div className="sf-loading-page"><div className="sf-spinner" />Loading...</div></AppLayout>;

  return (
    <AppLayout breadcrumb="Release Governance">
      <div className="sf-page-header"><h1>Release Governance</h1><p className="sf-page-header-sub">Proposal, approval, and audit trail for release readiness.</p></div>
      {error && <div className="sf-alert sf-alert-danger">{error}</div>}

      {/* Posture */}
      {posture && (
        <div className="sf-stats sf-mb-4">
          <div className="sf-stat-card"><div className="sf-stat-label">Eligibility</div><div className="sf-stat-value"><span className={`sf-badge ${ELIG_BADGE[posture.eligibility_status] || "sf-badge-neutral"}`}>{stageLabel(posture.eligibility_status)}</span></div></div>
          <div className="sf-stat-card"><div className="sf-stat-label">Proposals</div><div className="sf-stat-value">{posture.total_proposals}</div></div>
          <div className="sf-stat-card"><div className="sf-stat-label">Approved</div><div className="sf-stat-value" style={{ color: "var(--sf-success)" }}>{posture.approved_count}</div></div>
          <div className="sf-stat-card"><div className="sf-stat-label">Rejected</div><div className="sf-stat-value" style={{ color: "var(--sf-danger)" }}>{posture.rejected_count}</div></div>
        </div>
      )}

      {/* Blockers */}
      {posture && posture.blockers.length > 0 && (
        <div className="sf-card sf-mb-4"><div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Release Blockers ({posture.blockers.length})</h2></div><div className="sf-card-body" style={{ padding: 0 }}>
          <table className="sf-table"><thead><tr><th>Code</th><th>Category</th><th>Message</th></tr></thead><tbody>
            {posture.blockers.map((b, i) => <tr key={i}><td><span className="sf-badge sf-badge-danger">{b.code}</span></td><td><span className="sf-badge sf-badge-neutral">{b.category}</span></td><td>{b.message}</td></tr>)}
          </tbody></table>
        </div></div>
      )}

      {/* Propose Form */}
      <div className="sf-card sf-mb-4"><div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Propose Release</h2></div><div className="sf-card-body">
        <form onSubmit={handlePropose}>
          <div className="sf-flex sf-gap-3" style={{ flexWrap: "wrap" }}>
            <div className="sf-form-group" style={{ flex: 2, minWidth: 200 }}><label htmlFor="rel-title" className="sf-label">Title</label><input id="rel-title" className="sf-input" value={title} onChange={(e) => setTitle(e.target.value)} required placeholder="e.g. SecureFlow v1.0 Release" /></div>
            <div className="sf-form-group" style={{ flex: 1, minWidth: 120 }}><label htmlFor="rel-version" className="sf-label">Version</label><input id="rel-version" className="sf-input" value={version} onChange={(e) => setVersion(e.target.value)} required /></div>
            <div className="sf-form-group" style={{ flex: 1, minWidth: 120 }}><label htmlFor="rel-env" className="sf-label">Environment</label><select id="rel-env" className="sf-select" value={env} onChange={(e) => setEnv(e.target.value)}><option value="local">Local</option><option value="development">Development</option><option value="staging">Staging</option><option value="production">Production</option></select></div>
          </div>
          <div className="sf-form-group"><label htmlFor="rel-notes" className="sf-label">Release Notes (optional)</label><textarea id="rel-notes" className="sf-textarea" rows={3} value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Summary of changes..." /></div>
          <button type="submit" disabled={submitting} className="sf-btn sf-btn-primary">{submitting ? "Creating..." : "Create Proposal"}</button>
        </form>
      </div></div>

      {/* Proposal List */}
      <div className="sf-card sf-mb-4"><div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Proposals ({proposals.length})</h2></div><div className="sf-card-body" style={{ padding: proposals.length ? 0 : undefined }}>
        {proposals.length === 0 ? <div className="sf-empty"><div className="sf-empty-text">No release proposals yet.</div></div> : (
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

      {/* Selected Detail */}
      {selected && (
        <div className="sf-card sf-mb-4" style={{ borderColor: "var(--sf-primary)" }}><div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>{selected.title}</h2><span className={`sf-badge ${STATUS_BADGE[selected.status] || "sf-badge-neutral"}`}>{selected.status}</span></div><div className="sf-card-body">
          <div className="sf-flex sf-gap-4 sf-mb-4" style={{ flexWrap: "wrap", fontSize: "0.875rem" }}>
            <div><strong>Version:</strong> {selected.release_version}</div>
            <div><strong>Environment:</strong> {selected.target_environment}</div>
            <div><strong>Eligibility:</strong> <span className={`sf-badge ${ELIG_BADGE[selected.eligibility_status] || "sf-badge-neutral"}`}>{selected.eligibility_status}</span></div>
          </div>
          {selected.release_notes && <p style={{ fontSize: "0.875rem", color: "var(--sf-text-secondary)" }}>{selected.release_notes}</p>}
          {selected.rejection_reason && <div className="sf-alert sf-alert-danger">Rejection reason: {selected.rejection_reason}</div>}

          {/* Actions */}
          <div className="sf-flex sf-gap-2 sf-mt-4" style={{ flexWrap: "wrap", alignItems: "flex-end" }}>
            {(selected.status === "proposed" || selected.status === "ready_for_approval") && selected.eligibility_status === "eligible" && (
              <button onClick={handleApprove} className="sf-btn sf-btn-success">Approve Release</button>
            )}
            {selected.status === "approved" && <button onClick={handleAcknowledge} className="sf-btn sf-btn-primary">Acknowledge</button>}
            {!["approved", "acknowledged", "rejected"].includes(selected.status) && (
              <div className="sf-flex sf-gap-2 sf-items-center">
                <input value={rejectReason} onChange={(e) => setRejectReason(e.target.value)} className="sf-input" style={{ width: 200 }} placeholder="Rejection reason..." />
                <button onClick={handleReject} className="sf-btn sf-btn-danger">Reject</button>
              </div>
            )}
          </div>
          {selected.approved_at && <p className="sf-mt-2" style={{ fontSize: "0.8rem", color: "var(--sf-text-muted)" }}>Approved: {new Date(selected.approved_at).toLocaleString()}</p>}
          {selected.acknowledged_at && <p style={{ fontSize: "0.8rem", color: "var(--sf-text-muted)" }}>Acknowledged: {new Date(selected.acknowledged_at).toLocaleString()}</p>}
        </div></div>
      )}

      {/* History */}
      {history.length > 0 && (
        <div className="sf-card"><div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Release History ({history.length})</h2></div><div className="sf-card-body" style={{ padding: 0 }}>
          <table className="sf-table"><thead><tr><th>Event</th><th>Message</th><th>Time</th></tr></thead><tbody>
            {history.map((h) => <tr key={h.id}><td><span className="sf-badge sf-badge-primary">{h.event_type}</span></td><td style={{ fontSize: "0.85rem" }}>{h.message}</td><td style={{ fontSize: "0.8rem", color: "var(--sf-text-muted)", whiteSpace: "nowrap" }}>{new Date(h.created_at).toLocaleString()}</td></tr>)}
          </tbody></table>
        </div></div>
      )}
    </AppLayout>
  );
}
