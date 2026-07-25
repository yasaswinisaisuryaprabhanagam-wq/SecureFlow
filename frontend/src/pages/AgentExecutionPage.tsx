import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import AppLayout from "../components/AppLayout";
import {
  getNextExecutableAction,
  proposeExecutionRequest,
  listExecutionRequests,
  getExecutionRequest,
  updateExecutionInputs,
  approveExecutionRequest,
  rejectExecutionRequest,
  executeExecutionRequest,
  cancelExecutionRequest,
  NextExecutableAction,
  ExecutionRequestListItem,
  ExecutionRequestDetail,
  InputFieldDef,
} from "../api/agentExecution";

const STATUS_COLORS: Record<string, string> = {
  proposed: "#1565c0",
  inputs_required: "#f57f17",
  ready_for_approval: "#2e7d32",
  approved: "#1b5e20",
  rejected: "#c62828",
  executing: "#ff6f00",
  executed: "#1b5e20",
  failed: "#c62828",
  cancelled: "#9e9e9e",
  stale: "#e65100",
};

function StatusBadge({ status }: { status: string }) {
  return (
    <span style={{ background: STATUS_COLORS[status] || "#757575", color: "#fff", padding: "2px 8px", borderRadius: 4, fontSize: "0.8em" }}>
      {status.replace(/_/g, " ")}
    </span>
  );
}

export default function AgentExecutionPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const { token, logout } = useAuth();

  const [nextAction, setNextAction] = useState<NextExecutableAction | null>(null);
  const [requests, setRequests] = useState<ExecutionRequestListItem[]>([]);
  const [selectedReq, setSelectedReq] = useState<ExecutionRequestDetail | null>(null);
  const [proposeTitle, setProposeTitle] = useState("");
  const [inputValues, setInputValues] = useState<Record<string, string>>({});
  const [runtimeDiff, setRuntimeDiff] = useState("");
  const [rejectReason, setRejectReason] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!token || !projectId) return;
    loadNext();
    loadRequests();
  }, [token, projectId]);

  function loadNext() {
    if (!token || !projectId) return;
    getNextExecutableAction(token, projectId)
      .then(setNextAction)
      .catch((e) => { if (e?.status === 401) logout(); });
  }

  function loadRequests() {
    if (!token || !projectId) return;
    listExecutionRequests(token, projectId)
      .then(setRequests)
      .catch((e) => { if (e?.status === 401) logout(); });
  }

  async function handlePropose() {
    if (!token || !projectId || !nextAction?.action_type || !proposeTitle.trim()) return;
    setLoading(true); setError("");
    try {
      const req = await proposeExecutionRequest(token, projectId, proposeTitle.trim(), nextAction.action_type);
      setSelectedReq(req);
      setProposeTitle("");
      loadRequests();
      loadNext();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Proposal failed");
      if ((err as { status?: number })?.status === 401) logout();
    } finally { setLoading(false); }
  }

  async function handleUpdateInputs() {
    if (!token || !selectedReq) return;
    setLoading(true); setError("");
    try {
      const req = await updateExecutionInputs(token, selectedReq.id, inputValues);
      setSelectedReq(req);
      loadRequests();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Input update failed");
    } finally { setLoading(false); }
  }

  async function handleApprove() {
    if (!token || !selectedReq) return;
    setLoading(true); setError("");
    try {
      const req = await approveExecutionRequest(token, selectedReq.id);
      setSelectedReq(req);
      loadRequests();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Approval failed");
    } finally { setLoading(false); }
  }

  async function handleReject() {
    if (!token || !selectedReq) return;
    setLoading(true); setError("");
    try {
      const req = await rejectExecutionRequest(token, selectedReq.id, rejectReason);
      setSelectedReq(req);
      setRejectReason("");
      loadRequests();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Rejection failed");
    } finally { setLoading(false); }
  }

  async function handleExecute() {
    if (!token || !selectedReq) return;
    setLoading(true); setError("");
    try {
      const rt = runtimeDiff.trim() ? { diff_text: runtimeDiff } : undefined;
      const req = await executeExecutionRequest(token, selectedReq.id, rt);
      setSelectedReq(req);
      setRuntimeDiff("");
      loadRequests();
      loadNext();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Execution failed");
    } finally { setLoading(false); }
  }

  async function handleCancel() {
    if (!token || !selectedReq) return;
    setLoading(true); setError("");
    try {
      const req = await cancelExecutionRequest(token, selectedReq.id);
      setSelectedReq(req);
      loadRequests();
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Cancellation failed");
    } finally { setLoading(false); }
  }

  async function handleViewRequest(id: string) {
    if (!token) return;
    try {
      const req = await getExecutionRequest(token, id);
      setSelectedReq(req);
      if (req.provided_inputs_json) {
        try { setInputValues(JSON.parse(req.provided_inputs_json)); } catch { /* ignore */ }
      }
    } catch (err: unknown) {
      if ((err as { status?: number })?.status === 401) logout();
    }
  }

  const needsRuntimeDiff = selectedReq && ["generate_code_review", "generate_test_plan", "generate_security_test_plan", "generate_deployment_readiness"].includes(selectedReq.action_type);
  const stageLabel = (s: string) => s.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());

  // Parse required inputs from the selected request
  let requiredFields: InputFieldDef[] = [];
  if (selectedReq?.required_inputs_json) {
    try {
      const parsed = JSON.parse(selectedReq.required_inputs_json);
      requiredFields = parsed.stored_inputs || [];
    } catch { /* ignore */ }
  }

  return (
    <AppLayout breadcrumb="Agent Execution">
      <div className="sf-page-header">
        <h1>Agent Execution</h1>
        <p className="sf-page-header-sub">Human-in-the-loop specialist agent execution workflow.</p>
      </div>

      {error && <div className="sf-alert sf-alert-danger">{error}</div>}

      {/* Next Executable Action */}
      {nextAction && (
        <div className="sf-card sf-mb-4" style={{ borderColor: "var(--sf-primary)" }}>
          <div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Next Action</h2></div>
          <div className="sf-card-body">
          <p><strong>Current Stage:</strong> {stageLabel(nextAction.current_stage)}</p>
          <p><strong>Gate:</strong> {nextAction.gate_result} | <strong>Completion:</strong> {nextAction.completion_percent}%</p>

          {nextAction.is_executable ? (
            <>
              <p style={{ fontWeight: "bold", color: "#1b5e20" }}>{nextAction.label}</p>
              <p>{nextAction.description}</p>
              {nextAction.prerequisites && nextAction.prerequisites.length > 0 && (
                <div><strong>Prerequisites:</strong><ul>{nextAction.prerequisites.map((p, i) => <li key={i}>{p}</li>)}</ul></div>
              )}
              {nextAction.security_notes && nextAction.security_notes.length > 0 && (
                <div><strong>Security Notes:</strong><ul>{nextAction.security_notes.map((n, i) => <li key={i}>{n}</li>)}</ul></div>
              )}
              <div style={{ marginTop: 12 }}>
                <label htmlFor="propose-title">Request Title</label><br />
                <input id="propose-title" type="text" value={proposeTitle} onChange={(e) => setProposeTitle(e.target.value)} maxLength={300} style={{ width: "100%", padding: 6 }} />
                <button onClick={handlePropose} disabled={loading || !proposeTitle.trim()} style={{ marginTop: 8 }}>
                  {loading ? "Creating..." : "Create Execution Request"}
                </button>
              </div>
            </>
          ) : (
            <div>
              <p style={{ fontStyle: "italic", color: "#e65100" }}>This action is not executable via the execution workflow.</p>
              <p>{nextAction.navigation_guidance}</p>
            </div>
          )}
          </div>
        </div>
      )}

      {/* Execution Requests List */}
      <div className="sf-card sf-mb-4">
        <div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Execution Requests ({requests.length})</h2></div>
        <div className="sf-card-body" style={{ padding: requests.length ? 0 : undefined }}>
        {requests.length === 0 ? <div className="sf-empty"><div className="sf-empty-text">No execution requests yet.</div></div> : (
        <table className="sf-table sf-table-clickable">
            <thead>
              <tr>
                <th>Title</th>
                <th>Action</th>
                <th>Status</th>
                <th>Result</th>
                <th>Created</th>
              </tr>
            </thead>
          <tbody>
            {requests.map((r) => (
              <tr key={r.id} onClick={() => handleViewRequest(r.id)} role="button" tabIndex={0} onKeyDown={(e) => { if (e.key === "Enter") handleViewRequest(r.id); }}>
                <td style={{ fontWeight: 600 }}>{r.title}</td>
                <td>{stageLabel(r.action_type)}</td>
                <td><StatusBadge status={r.status} /></td>
                <td>{r.result_artifact_id ? <Link to={`/projects/${projectId}/${r.target_stage.replace(/_/g, "-")}`}>View Artifact</Link> : "—"}</td>
                <td style={{ fontSize: "0.8rem", color: "var(--sf-text-muted)" }}>{new Date(r.created_at).toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
        )}
        </div>
      </div>

      {/* Selected Request Detail */}
      {selectedReq && (
        <div className="sf-card sf-mb-4" style={{ borderColor: "var(--sf-primary)" }}>
          <div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Request Detail</h2></div>
          <div className="sf-card-body">
          <p><strong>Title:</strong> {selectedReq.title}</p>
          <p><strong>Action:</strong> {stageLabel(selectedReq.action_type)}</p>
          <p><strong>Agent:</strong> {stageLabel(selectedReq.specialist_agent)}</p>
          <p><strong>Status:</strong> <StatusBadge status={selectedReq.status} /></p>

          {selectedReq.stale_reason && (
            <div style={{ color: "#c62828", marginBottom: 8, padding: 8, border: "1px solid #c62828", borderRadius: 4, background: "#ffebee" }}>
              <strong>Stale:</strong> {selectedReq.stale_reason}
            </div>
          )}

          {selectedReq.failure_reason && (
            <div style={{ color: "#c62828", marginBottom: 8 }}><strong>Failure:</strong> {selectedReq.failure_reason}</div>
          )}

          {/* Prerequisites */}
          {selectedReq.prerequisite_summary_json && (() => {
            try {
              const prereqs = JSON.parse(selectedReq.prerequisite_summary_json);
              return prereqs.length > 0 ? (
                <div><strong>Prerequisites:</strong><ul>{prereqs.map((p: string, i: number) => <li key={i}>{p}</li>)}</ul></div>
              ) : null;
            } catch { return null; }
          })()}

          {/* Input Form */}
          {(selectedReq.status === "proposed" || selectedReq.status === "inputs_required") && requiredFields.length > 0 && (
            <div style={{ marginTop: 12, padding: 12, border: "1px solid #ccc", borderRadius: 4 }}>
              <h3>Required Inputs</h3>
              {requiredFields.map((f) => (
                <div key={f.name} style={{ marginBottom: 8 }}>
                  <label htmlFor={`input-${f.name}`}>{f.label}{f.required ? " *" : ""}</label>
                  {f.description && <div style={{ fontSize: "0.85em", color: "#666" }}>{f.description}</div>}
                  {f.field_type === "select" ? (
                    <select id={`input-${f.name}`} value={inputValues[f.name] || ""} onChange={(e) => setInputValues({ ...inputValues, [f.name]: e.target.value })} style={{ width: "100%", padding: 6 }}>
                      <option value="">Select...</option>
                      {f.options.map((o) => <option key={o} value={o}>{o}</option>)}
                    </select>
                  ) : f.field_type === "text" ? (
                    <textarea id={`input-${f.name}`} value={inputValues[f.name] || ""} onChange={(e) => setInputValues({ ...inputValues, [f.name]: e.target.value })} maxLength={f.max_length} rows={4} style={{ width: "100%", padding: 6 }} />
                  ) : (
                    <input id={`input-${f.name}`} type="text" value={inputValues[f.name] || ""} onChange={(e) => setInputValues({ ...inputValues, [f.name]: e.target.value })} maxLength={f.max_length} style={{ width: "100%", padding: 6 }} />
                  )}
                </div>
              ))}
              <button onClick={handleUpdateInputs} disabled={loading}>{loading ? "Saving..." : "Save Inputs"}</button>
            </div>
          )}

          {/* Approval Panel */}
          {selectedReq.status === "ready_for_approval" && (
            <div style={{ marginTop: 12, display: "flex", gap: 8, alignItems: "flex-end" }}>
              <button onClick={handleApprove} disabled={loading} style={{ background: "#1b5e20", color: "#fff", padding: "8px 16px", border: "none", borderRadius: 4 }}>
                {loading ? "Approving..." : "Approve"}
              </button>
              <div>
                <label htmlFor="reject-reason">Rejection Reason</label><br />
                <input id="reject-reason" type="text" value={rejectReason} onChange={(e) => setRejectReason(e.target.value)} maxLength={2000} style={{ padding: 6 }} />
              </div>
              <button onClick={handleReject} disabled={loading} style={{ background: "#c62828", color: "#fff", padding: "8px 16px", border: "none", borderRadius: 4 }}>
                Reject
              </button>
            </div>
          )}

          {/* Execute Panel */}
          {selectedReq.status === "approved" && (
            <div style={{ marginTop: 12 }}>
              {needsRuntimeDiff && (
                <div style={{ marginBottom: 8 }}>
                  <label htmlFor="runtime-diff">Runtime Diff (required)</label>
                  <textarea id="runtime-diff" value={runtimeDiff} onChange={(e) => setRuntimeDiff(e.target.value)} rows={8} style={{ width: "100%", padding: 6, fontFamily: "monospace" }} placeholder="Paste unified diff here..." />
                </div>
              )}
              <button onClick={handleExecute} disabled={loading || (!!needsRuntimeDiff && !runtimeDiff.trim())} style={{ background: "#1565c0", color: "#fff", padding: "8px 16px", border: "none", borderRadius: 4 }} title={needsRuntimeDiff && !runtimeDiff.trim() ? "Runtime diff is required" : undefined}>
                {loading ? "Executing..." : "Execute"}
              </button>
              {needsRuntimeDiff && !runtimeDiff.trim() && (
                <span style={{ color: "#e65100", marginLeft: 8 }}>Runtime diff input required before execution.</span>
              )}
            </div>
          )}

          {/* Cancel */}
          {["proposed", "inputs_required", "ready_for_approval", "approved"].includes(selectedReq.status) && (
            <div style={{ marginTop: 12 }}>
              <button onClick={handleCancel} disabled={loading} style={{ background: "#9e9e9e", color: "#fff", padding: "8px 16px", border: "none", borderRadius: 4 }}>
                Cancel Request
              </button>
            </div>
          )}

          {/* Result Link */}
          {selectedReq.result_artifact_id && (
            <div style={{ marginTop: 12, padding: 8, border: "1px solid #1b5e20", borderRadius: 4, background: "#e8f5e9" }}>
              <strong>Result Artifact:</strong> {selectedReq.result_artifact_type?.replace(/_/g, " ")} — ID: {selectedReq.result_artifact_id}
              <div style={{ fontSize: "0.85em", color: "#666", marginTop: 4 }}>
                Note: The generated artifact still requires its own human approval.
              </div>
            </div>
          )}

          {/* Timestamps */}
          <div style={{ marginTop: 12, fontSize: "0.85em", color: "#666" }}>
            <p>Created: {new Date(selectedReq.created_at).toLocaleString()}</p>
            {selectedReq.approved_at && <p>Approved: {new Date(selectedReq.approved_at).toLocaleString()}</p>}
            {selectedReq.executed_at && <p>Executed: {new Date(selectedReq.executed_at).toLocaleString()}</p>}
            {selectedReq.rejected_at && <p>Rejected: {new Date(selectedReq.rejected_at).toLocaleString()}</p>}
            {selectedReq.cancelled_at && <p>Cancelled: {new Date(selectedReq.cancelled_at).toLocaleString()}</p>}
          </div>
          </div>
        </div>
      )}
    </AppLayout>
  );
}

