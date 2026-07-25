import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import AppLayout from "../components/AppLayout";
import {
  getObservability,
  ObservabilityResponse,
  EventItem,
} from "../api/agentExecutionObservability";

const STATUS_COLORS: Record<string, string> = {
  executed: "sf-badge-success", failed: "sf-badge-danger", stale: "sf-badge-warning",
  cancelled: "sf-badge-neutral", approved: "sf-badge-primary", rejected: "sf-badge-danger",
  proposed: "sf-badge-primary", inputs_required: "sf-badge-warning",
  ready_for_approval: "sf-badge-success", executing: "sf-badge-primary",
};

const CAT_COLORS: Record<string, string> = {
  validation_error: "sf-badge-warning", stale_request: "sf-badge-warning",
  specialist_service_error: "sf-badge-danger", llm_provider_error: "sf-badge-danger",
  timeout: "sf-badge-danger", unknown_safe_failure: "sf-badge-neutral",
  missing_input: "sf-badge-warning", ownership_error: "sf-badge-danger",
};

export default function AgentExecutionObservabilityPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const { token, logout } = useAuth();
  const [data, setData] = useState<ObservabilityResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selectedReqId, setSelectedReqId] = useState<string | null>(null);
  const [filterAction, setFilterAction] = useState("");
  const [filterStatus, setFilterStatus] = useState("");
  const [filterAgent, setFilterAgent] = useState("");

  useEffect(() => {
    if (!token || !projectId) return;
    setLoading(true);
    getObservability(token, projectId)
      .then(setData)
      .catch((e) => {
        if (e?.status === 401) logout();
        else setError(e?.message || "Failed to load observability data");
      })
      .finally(() => setLoading(false));
  }, [token, projectId]);

  if (loading) return <AppLayout><div className="sf-loading-page"><div className="sf-spinner" />Loading observability...</div></AppLayout>;

  const stageLabel = (s: string) => s.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());

  const filteredTimeline = data?.timeline.filter((t) => {
    if (filterAction && t.action_type !== filterAction) return false;
    if (filterStatus && t.status !== filterStatus) return false;
    if (filterAgent && t.specialist_agent !== filterAgent) return false;
    return true;
  }) || [];

  const selectedGroup = data?.event_groups.find((g) => g.request_id === selectedReqId);
  const selectedReq = data?.requests.find((r) => r.request_id === selectedReqId);

  const uniqueActions = [...new Set(data?.timeline.map((t) => t.action_type) || [])];
  const uniqueStatuses = [...new Set(data?.timeline.map((t) => t.status) || [])];
  const uniqueAgents = [...new Set(data?.timeline.map((t) => t.specialist_agent) || [])];

  return (
    <AppLayout breadcrumb="Observability">
      <div className="sf-page-header">
        <h1>Agent Execution Observability</h1>
        <p className="sf-page-header-sub">Run history, timelines, metrics, and safe debugging for execution requests.</p>
      </div>

      {error && <div className="sf-alert sf-alert-danger">{error}</div>}

      {data && (
        <>
          {/* Summary */}
          <div className="sf-alert sf-alert-info sf-mb-4">{data.summary}</div>

          {/* Metrics Cards */}
          <div className="sf-stats">
            <div className="sf-stat-card"><div className="sf-stat-label">Total Requests</div><div className="sf-stat-value">{data.metrics.total_requests}</div></div>
            <div className="sf-stat-card"><div className="sf-stat-label">Succeeded</div><div className="sf-stat-value" style={{ color: "var(--sf-success)" }}>{data.metrics.success_count}</div></div>
            <div className="sf-stat-card"><div className="sf-stat-label">Failed</div><div className="sf-stat-value" style={{ color: "var(--sf-danger)" }}>{data.metrics.failure_count}</div></div>
            <div className="sf-stat-card"><div className="sf-stat-label">Stale</div><div className="sf-stat-value" style={{ color: "var(--sf-warning)" }}>{data.metrics.stale_count}</div></div>
            <div className="sf-stat-card"><div className="sf-stat-label">Avg Duration</div><div className="sf-stat-value">{data.metrics.average_execution_duration_ms}ms</div></div>
            <div className="sf-stat-card"><div className="sf-stat-label">Events</div><div className="sf-stat-value">{data.metrics.total_events}</div></div>
          </div>

          {/* Filters */}
          <div className="sf-card sf-mb-4">
            <div className="sf-card-body sf-flex sf-gap-3" style={{ flexWrap: "wrap", alignItems: "flex-end" }}>
              <div className="sf-form-group" style={{ marginBottom: 0 }}>
                <label htmlFor="filter-action" className="sf-label">Action Type</label>
                <select id="filter-action" className="sf-select" value={filterAction} onChange={(e) => setFilterAction(e.target.value)} style={{ width: "auto" }}>
                  <option value="">All</option>
                  {uniqueActions.map((a) => <option key={a} value={a}>{stageLabel(a)}</option>)}
                </select>
              </div>
              <div className="sf-form-group" style={{ marginBottom: 0 }}>
                <label htmlFor="filter-status" className="sf-label">Status</label>
                <select id="filter-status" className="sf-select" value={filterStatus} onChange={(e) => setFilterStatus(e.target.value)} style={{ width: "auto" }}>
                  <option value="">All</option>
                  {uniqueStatuses.map((s) => <option key={s} value={s}>{stageLabel(s)}</option>)}
                </select>
              </div>
              <div className="sf-form-group" style={{ marginBottom: 0 }}>
                <label htmlFor="filter-agent" className="sf-label">Agent</label>
                <select id="filter-agent" className="sf-select" value={filterAgent} onChange={(e) => setFilterAgent(e.target.value)} style={{ width: "auto" }}>
                  <option value="">All</option>
                  {uniqueAgents.map((a) => <option key={a} value={a}>{stageLabel(a)}</option>)}
                </select>
              </div>
              <button className="sf-btn sf-btn-secondary sf-btn-sm" onClick={() => { setFilterAction(""); setFilterStatus(""); setFilterAgent(""); }}>Clear</button>
            </div>
          </div>

          {/* Run History Table */}
          <div className="sf-card sf-mb-4">
            <div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Run History ({filteredTimeline.length})</h2></div>
            <div className="sf-card-body" style={{ padding: filteredTimeline.length ? 0 : undefined }}>
              {filteredTimeline.length === 0 ? (
                <div className="sf-empty"><div className="sf-empty-icon">📊</div><div className="sf-empty-text">No execution requests match filters.</div></div>
              ) : (
                <table className="sf-table sf-table-clickable">
                  <thead><tr><th>Title</th><th>Action</th><th>Agent</th><th>Status</th><th>Duration</th><th>Failure</th><th>Created</th></tr></thead>
                  <tbody>
                    {filteredTimeline.map((t) => (
                      <tr key={t.request_id} onClick={() => setSelectedReqId(t.request_id)} style={selectedReqId === t.request_id ? { background: "var(--sf-primary-light)" } : {}}>
                        <td style={{ fontWeight: 600 }}>{t.title}</td>
                        <td>{stageLabel(t.action_type)}</td>
                        <td>{stageLabel(t.specialist_agent)}</td>
                        <td><span className={`sf-badge ${STATUS_COLORS[t.status] || "sf-badge-neutral"}`}>{t.status}</span></td>
                        <td>{t.duration_ms != null ? `${t.duration_ms}ms` : "—"}</td>
                        <td>{t.current_failure_category ? <span className={`sf-badge ${CAT_COLORS[t.current_failure_category] || "sf-badge-neutral"}`}>{t.current_failure_category}</span> : "—"}</td>
                        <td style={{ fontSize: "0.8rem", color: "var(--sf-text-muted)" }}>{t.created_at ? new Date(t.created_at).toLocaleString() : "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
          </div>

          {/* Selected Request Timeline */}
          {selectedReq && (
            <div className="sf-card sf-mb-4" style={{ borderColor: "var(--sf-primary)" }}>
              <div className="sf-card-header">
                <h2 style={{ fontSize: "1rem" }}>Request Timeline: {selectedReq.title}</h2>
                <span className={`sf-badge ${STATUS_COLORS[selectedReq.status] || "sf-badge-neutral"}`}>{selectedReq.status}</span>
              </div>
              <div className="sf-card-body">
                <div className="sf-flex sf-gap-4 sf-mb-4" style={{ flexWrap: "wrap", fontSize: "0.875rem" }}>
                  <div><strong>Action:</strong> {stageLabel(selectedReq.action_type)}</div>
                  <div><strong>Agent:</strong> {stageLabel(selectedReq.specialist_agent)}</div>
                  {selectedReq.duration_ms != null && <div><strong>Duration:</strong> {selectedReq.duration_ms}ms</div>}
                  {selectedReq.result_artifact_id && <div><strong>Result:</strong> {selectedReq.result_artifact_type} <Link to={`/projects/${projectId}/agent-execution`}>View</Link></div>}
                </div>

                {selectedReq.failure_category && (
                  <div className="sf-alert sf-alert-danger sf-mb-4">
                    <strong>Failure:</strong> <span className={`sf-badge ${CAT_COLORS[selectedReq.failure_category] || "sf-badge-neutral"}`}>{selectedReq.failure_category}</span>
                    {selectedReq.safe_debug_summary && <div className="sf-mt-2" style={{ fontSize: "0.85rem" }}>{selectedReq.safe_debug_summary}</div>}
                  </div>
                )}

                {/* Event List */}
                {selectedGroup && selectedGroup.events.length > 0 ? (
                  <div>
                    <h3 className="sf-section-title">Events ({selectedGroup.events.length})</h3>
                    <table className="sf-table">
                      <thead><tr><th>Type</th><th>Category</th><th>Status</th><th>Message</th><th>Duration</th><th>Time</th></tr></thead>
                      <tbody>
                        {selectedGroup.events.map((ev: EventItem) => (
                          <tr key={ev.event_id}>
                            <td><span className="sf-badge sf-badge-primary">{ev.event_type}</span></td>
                            <td><span className="sf-badge sf-badge-neutral">{ev.event_category}</span></td>
                            <td><span className={`sf-badge ${STATUS_COLORS[ev.event_status] || "sf-badge-neutral"}`}>{ev.event_status}</span></td>
                            <td style={{ fontSize: "0.85rem" }}>{ev.message}</td>
                            <td>{ev.duration_ms != null ? `${ev.duration_ms}ms` : "—"}</td>
                            <td style={{ fontSize: "0.8rem", color: "var(--sf-text-muted)", whiteSpace: "nowrap" }}>{ev.created_at ? new Date(ev.created_at).toLocaleString() : "—"}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <div className="sf-empty"><div className="sf-empty-text">No events recorded for this request yet.</div></div>
                )}
              </div>
            </div>
          )}

          {/* Agent Breakdown */}
          {data.agent_breakdown.length > 0 && (
            <div className="sf-card sf-mb-4">
              <div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Agent Breakdown</h2></div>
              <div className="sf-card-body" style={{ padding: 0 }}>
                <table className="sf-table">
                  <thead><tr><th>Agent</th><th>Requests</th><th>Succeeded</th><th>Failed</th><th>Stale</th><th>Avg Duration</th><th>Top Failure</th></tr></thead>
                  <tbody>
                    {data.agent_breakdown.map((a) => (
                      <tr key={a.specialist_agent}>
                        <td style={{ fontWeight: 600 }}>{stageLabel(a.specialist_agent)}</td>
                        <td>{a.request_count}</td>
                        <td style={{ color: "var(--sf-success)" }}>{a.success_count}</td>
                        <td style={{ color: "var(--sf-danger)" }}>{a.failure_count}</td>
                        <td style={{ color: "var(--sf-warning)" }}>{a.stale_count}</td>
                        <td>{a.average_duration_ms}ms</td>
                        <td>{a.most_common_failure_category ? <span className={`sf-badge ${CAT_COLORS[a.most_common_failure_category] || "sf-badge-neutral"}`}>{a.most_common_failure_category}</span> : "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Debug Notes */}
          {data.safe_debug_notes.length > 0 && (
            <div className="sf-card sf-mb-4">
              <div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Safe Debug Notes</h2></div>
              <div className="sf-card-body">
                <ul style={{ paddingLeft: 20 }}>
                  {data.safe_debug_notes.map((n, i) => <li key={i} style={{ marginBottom: 4, fontSize: "0.875rem" }}>{n}</li>)}
                </ul>
              </div>
            </div>
          )}

          <div style={{ fontSize: "0.8rem", color: "var(--sf-text-muted)", textAlign: "center" }}>
            <Link to={`/projects/${projectId}/agent-execution`}>&larr; Back to Agent Execution</Link>
          </div>
        </>
      )}
    </AppLayout>
  );
}
