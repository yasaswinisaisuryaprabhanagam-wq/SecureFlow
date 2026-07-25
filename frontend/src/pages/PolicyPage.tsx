import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import AppLayout from "../components/AppLayout";
import {
  getPolicyPosture, evaluatePolicy, listPolicyDecisions, getPolicyDecision,
  PolicyPosture, PolicyEvalResult, PolicyDecisionItem, PolicyDecisionFull,
} from "../api/policy";

const EFFECT_BADGE: Record<string, string> = {
  allow: "sf-badge-success", deny: "sf-badge-danger", needs_human_review: "sf-badge-warning",
};

export default function PolicyPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const { token, logout } = useAuth();
  const [posture, setPosture] = useState<PolicyPosture | null>(null);
  const [evalResult, setEvalResult] = useState<PolicyEvalResult | null>(null);
  const [decisions, setDecisions] = useState<PolicyDecisionItem[]>([]);
  const [selectedDecision, setSelectedDecision] = useState<PolicyDecisionFull | null>(null);
  const [loading, setLoading] = useState(true);
  const [evaluating, setEvaluating] = useState(false);
  const [error, setError] = useState("");

  // Evaluate form
  const [actionName, setActionName] = useState("generate_planning_draft");
  const [resourceType, setResourceType] = useState("planning_draft");
  const [resourceId, setResourceId] = useState("");
  const [payloadTitle, setPayloadTitle] = useState("");
  const [payloadText, setPayloadText] = useState("");

  // Filters
  const [filterEffect, setFilterEffect] = useState("");

  useEffect(() => {
    if (!token || !projectId) return;
    loadPosture();
    loadDecisions();
  }, [token, projectId]);

  function loadPosture() {
    if (!token || !projectId) return;
    getPolicyPosture(token, projectId).then(setPosture).catch((e) => { if (e?.status === 401) logout(); }).finally(() => setLoading(false));
  }

  function loadDecisions() {
    if (!token || !projectId) return;
    const params: Record<string, string> = {};
    if (filterEffect) params.effect = filterEffect;
    listPolicyDecisions(token, projectId, Object.keys(params).length ? params : undefined).then(setDecisions).catch(() => {});
  }

  async function handleEvaluate(e: React.FormEvent) {
    e.preventDefault();
    if (!token || !projectId) return;
    setEvaluating(true); setError(""); setEvalResult(null);
    try {
      const payload: Record<string, string> = {};
      if (payloadTitle) payload.title = payloadTitle;
      if (payloadText) payload.text = payloadText;
      const result = await evaluatePolicy(token, projectId, {
        action_name: actionName, resource_type: resourceType,
        resource_id: resourceId || null,
        payload: Object.keys(payload).length ? payload : undefined,
      });
      setEvalResult(result);
      loadDecisions();
      loadPosture();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Evaluation failed");
      if ((err as { status?: number })?.status === 401) logout();
    } finally { setEvaluating(false); }
  }

  async function handleViewDecision(id: string) {
    if (!token) return;
    try { setSelectedDecision(await getPolicyDecision(token, id)); } catch {}
  }

  const stageLabel = (s: string) => s.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());

  if (loading) return <AppLayout><div className="sf-loading-page"><div className="sf-spinner" />Loading policy...</div></AppLayout>;

  return (
    <AppLayout breadcrumb="Policy Engine">
      <div className="sf-page-header">
        <h1>Policy Engine</h1>
        <p className="sf-page-header-sub">Deterministic policy evaluation, prompt-injection defense, and safety checks.</p>
      </div>

      {error && <div className="sf-alert sf-alert-danger">{error}</div>}

      {/* Posture Card */}
      {posture && (
        <div className="sf-stats sf-mb-4">
          <div className="sf-stat-card"><div className="sf-stat-label">Total Decisions</div><div className="sf-stat-value">{posture.total_decisions}</div></div>
          <div className="sf-stat-card"><div className="sf-stat-label">Allowed</div><div className="sf-stat-value" style={{ color: "var(--sf-success)" }}>{posture.recent_allows}</div></div>
          <div className="sf-stat-card"><div className="sf-stat-label">Denied</div><div className="sf-stat-value" style={{ color: "var(--sf-danger)" }}>{posture.recent_denials}</div></div>
          <div className="sf-stat-card"><div className="sf-stat-label">Needs Review</div><div className="sf-stat-value" style={{ color: "var(--sf-warning)" }}>{posture.recent_reviews}</div></div>
        </div>
      )}

      {/* Evaluate Form */}
      <div className="sf-card sf-mb-4">
        <div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Evaluate Policy</h2></div>
        <div className="sf-card-body">
          <form onSubmit={handleEvaluate}>
            <div className="sf-flex sf-gap-3" style={{ flexWrap: "wrap" }}>
              <div className="sf-form-group" style={{ flex: 1, minWidth: 180 }}>
                <label htmlFor="pol-action" className="sf-label">Action</label>
                <select id="pol-action" className="sf-select" value={actionName} onChange={(e) => setActionName(e.target.value)}>
                  <option value="generate_planning_draft">Generate Planning Draft</option>
                  <option value="generate_design_artifact">Generate Design Artifact</option>
                  <option value="generate_security_review">Generate Security Review</option>
                  <option value="generate_development_plan">Generate Development Plan</option>
                  <option value="generate_code_review">Generate Code Review</option>
                  <option value="generate_test_plan">Generate Test Plan</option>
                  <option value="generate_security_test_plan">Generate Security Test Plan</option>
                  <option value="generate_deployment_readiness">Generate Deployment Readiness</option>
                  <option value="approve_artifact">Approve Artifact</option>
                  <option value="execute_request">Execute Request</option>
                  <option value="view_observability">View Observability</option>
                </select>
              </div>
              <div className="sf-form-group" style={{ flex: 1, minWidth: 150 }}>
                <label htmlFor="pol-resource" className="sf-label">Resource Type</label>
                <input id="pol-resource" className="sf-input" value={resourceType} onChange={(e) => setResourceType(e.target.value)} />
              </div>
              <div className="sf-form-group" style={{ flex: 1, minWidth: 150 }}>
                <label htmlFor="pol-resid" className="sf-label">Resource ID (optional)</label>
                <input id="pol-resid" className="sf-input" value={resourceId} onChange={(e) => setResourceId(e.target.value)} placeholder="Optional" />
              </div>
            </div>
            <div className="sf-form-group">
              <label htmlFor="pol-title" className="sf-label">Payload Title (optional)</label>
              <input id="pol-title" className="sf-input" value={payloadTitle} onChange={(e) => setPayloadTitle(e.target.value)} placeholder="e.g. My Code Review" />
            </div>
            <div className="sf-form-group">
              <label htmlFor="pol-text" className="sf-label">Payload Text (optional — tests content safety)</label>
              <textarea id="pol-text" className="sf-textarea" rows={3} value={payloadText} onChange={(e) => setPayloadText(e.target.value)} placeholder="Paste text to check for prompt injection or secret-like content..." />
            </div>
            <button type="submit" disabled={evaluating} className="sf-btn sf-btn-primary">
              {evaluating ? "Evaluating..." : "Evaluate Policy"}
            </button>
          </form>
        </div>
      </div>

      {/* Evaluation Result */}
      {evalResult && (
        <div className="sf-card sf-mb-4" style={{ borderColor: evalResult.effect === "allow" ? "var(--sf-success)" : evalResult.effect === "deny" ? "var(--sf-danger)" : "var(--sf-warning)" }}>
          <div className="sf-card-header">
            <h2 style={{ fontSize: "1rem" }}>Policy Result</h2>
            <span className={`sf-badge ${EFFECT_BADGE[evalResult.effect] || "sf-badge-neutral"}`}>{evalResult.effect.replace(/_/g, " ")}</span>
          </div>
          <div className="sf-card-body">
            <p><strong>Decision:</strong> {evalResult.decision_code.replace(/_/g, " ")}</p>
            <p><strong>Reason:</strong> {evalResult.reason_summary}</p>

            {evalResult.blockers.length > 0 && (
              <div className="sf-mt-3">
                <h3 className="sf-section-title">Blockers</h3>
                <table className="sf-table">
                  <thead><tr><th>Code</th><th>Category</th><th>Message</th></tr></thead>
                  <tbody>{evalResult.blockers.map((b, i) => (
                    <tr key={i}><td><span className="sf-badge sf-badge-danger">{b.code}</span></td><td><span className="sf-badge sf-badge-neutral">{b.category}</span></td><td>{b.message}</td></tr>
                  ))}</tbody>
                </table>
              </div>
            )}

            {evalResult.warnings.length > 0 && (
              <div className="sf-mt-3">
                <h3 className="sf-section-title">Warnings</h3>
                <table className="sf-table">
                  <thead><tr><th>Code</th><th>Category</th><th>Message</th></tr></thead>
                  <tbody>{evalResult.warnings.map((w, i) => (
                    <tr key={i}><td><span className="sf-badge sf-badge-warning">{w.code}</span></td><td><span className="sf-badge sf-badge-neutral">{w.category}</span></td><td>{w.message}</td></tr>
                  ))}</tbody>
                </table>
              </div>
            )}

            {evalResult.recommendations.length > 0 && (
              <div className="sf-alert sf-alert-info sf-mt-3"><strong>Recommendations:</strong><ul style={{ paddingLeft: 20, margin: "4px 0 0" }}>{evalResult.recommendations.map((r, i) => <li key={i}>{r}</li>)}</ul></div>
            )}

            <div className="sf-mt-3">
              <h3 className="sf-section-title">Safe Context</h3>
              <div className="sf-flex sf-gap-2" style={{ flexWrap: "wrap" }}>
                {Object.entries(evalResult.safe_context).map(([k, v]) => (
                  <span key={k} className={`sf-badge ${v ? "sf-badge-success" : "sf-badge-danger"}`}>{k.replace(/_/g, " ")}: {v ? "yes" : "no"}</span>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Filter */}
      <div className="sf-card sf-mb-4">
        <div className="sf-card-body sf-flex sf-gap-3 sf-items-center">
          <div className="sf-form-group" style={{ marginBottom: 0 }}>
            <label htmlFor="filter-effect" className="sf-label">Filter by Effect</label>
            <select id="filter-effect" className="sf-select" value={filterEffect} onChange={(e) => { setFilterEffect(e.target.value); setTimeout(loadDecisions, 0); }} style={{ width: "auto" }}>
              <option value="">All</option>
              <option value="allow">Allow</option>
              <option value="deny">Deny</option>
              <option value="needs_human_review">Needs Review</option>
            </select>
          </div>
        </div>
      </div>

      {/* Decision List */}
      <div className="sf-card sf-mb-4">
        <div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Policy Decisions ({decisions.length})</h2></div>
        <div className="sf-card-body" style={{ padding: decisions.length ? 0 : undefined }}>
          {decisions.length === 0 ? (
            <div className="sf-empty"><div className="sf-empty-icon">🛡️</div><div className="sf-empty-text">No policy decisions yet.</div></div>
          ) : (
            <table className="sf-table sf-table-clickable">
              <thead><tr><th>Action</th><th>Resource</th><th>Effect</th><th>Code</th><th>Reason</th><th>Time</th></tr></thead>
              <tbody>{decisions.map((d) => (
                <tr key={d.id} onClick={() => handleViewDecision(d.id)} style={selectedDecision?.id === d.id ? { background: "var(--sf-primary-light)" } : {}}>
                  <td>{stageLabel(d.action_name)}</td>
                  <td><span className="sf-badge sf-badge-neutral">{d.resource_type}</span></td>
                  <td><span className={`sf-badge ${EFFECT_BADGE[d.effect] || "sf-badge-neutral"}`}>{d.effect.replace(/_/g, " ")}</span></td>
                  <td>{d.decision_code.replace(/_/g, " ")}</td>
                  <td style={{ fontSize: "0.85rem" }}>{d.reason_summary}</td>
                  <td style={{ fontSize: "0.8rem", color: "var(--sf-text-muted)", whiteSpace: "nowrap" }}>{new Date(d.created_at).toLocaleString()}</td>
                </tr>
              ))}</tbody>
            </table>
          )}
        </div>
      </div>

      {/* Decision Detail */}
      {selectedDecision && (
        <div className="sf-card sf-mb-4" style={{ borderColor: "var(--sf-primary)" }}>
          <div className="sf-card-header">
            <h2 style={{ fontSize: "1rem" }}>Decision Detail</h2>
            <span className={`sf-badge ${EFFECT_BADGE[selectedDecision.effect] || "sf-badge-neutral"}`}>{selectedDecision.effect}</span>
          </div>
          <div className="sf-card-body">
            <div className="sf-flex sf-gap-4 sf-mb-4" style={{ flexWrap: "wrap", fontSize: "0.875rem" }}>
              <div><strong>Action:</strong> {stageLabel(selectedDecision.action_name)}</div>
              <div><strong>Resource:</strong> {selectedDecision.resource_type}</div>
              <div><strong>Code:</strong> {selectedDecision.decision_code}</div>
              <div><strong>Version:</strong> {selectedDecision.policy_version}</div>
            </div>
            <p><strong>Reason:</strong> {selectedDecision.reason_summary}</p>
            {selectedDecision.blockers_json && (() => {
              try { const b = JSON.parse(selectedDecision.blockers_json); return b.length ? (
                <div className="sf-mt-3"><h3 className="sf-section-title">Blockers</h3>{b.map((x: { code: string; message: string; category: string }, i: number) => (
                  <div key={i} className="sf-alert sf-alert-danger" style={{ marginBottom: 4 }}><span className="sf-badge sf-badge-danger">{x.code}</span> [{x.category}] {x.message}</div>
                ))}</div>
              ) : null; } catch { return null; }
            })()}
            {selectedDecision.safe_context_json && (() => {
              try { const ctx = JSON.parse(selectedDecision.safe_context_json); return (
                <div className="sf-mt-3"><h3 className="sf-section-title">Safe Context</h3><div className="sf-flex sf-gap-2" style={{ flexWrap: "wrap" }}>{Object.entries(ctx).map(([k, v]) => (
                  <span key={k} className={`sf-badge ${v ? "sf-badge-success" : "sf-badge-danger"}`}>{k.replace(/_/g, " ")}: {String(v)}</span>
                ))}</div></div>
              ); } catch { return null; }
            })()}
          </div>
        </div>
      )}
    </AppLayout>
  );
}
