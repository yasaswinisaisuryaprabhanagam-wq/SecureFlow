import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import AppLayout from "../components/AppLayout";
import {
  getOrchestrationState,
  generateOrchestrationSnapshot,
  listOrchestrationSnapshots,
  getOrchestrationSnapshot,
  acknowledgeOrchestrationSnapshot,
  archiveOrchestrationSnapshot,
  OrchestrationState,
  OrchestrationSnapshotListItem,
  OrchestrationSnapshotDetail,
  StageResult,
  ActionRec,
} from "../api/orchestration";

const STAGE_LABELS: Record<string, string> = {
  planning: "Planning",
  design: "Design",
  security_review: "Security Review",
  development_plan: "Development Plan",
  code_review: "Code Review",
  test_plan: "Test Plan",
  security_test_plan: "Security Test Plan",
  deployment_readiness: "Deployment Readiness",
};

export default function OrchestrationPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const { token, logout } = useAuth();

  const [state, setState] = useState<OrchestrationState | null>(null);
  const [snapshots, setSnapshots] = useState<OrchestrationSnapshotListItem[]>([]);
  const [selectedSnapshot, setSelectedSnapshot] = useState<OrchestrationSnapshotDetail | null>(null);
  const [snapshotTitle, setSnapshotTitle] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!token || !projectId) return;
    loadState();
    loadSnapshots();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token, projectId]);

  function loadState() {
    if (!token || !projectId) return;
    getOrchestrationState(token, projectId)
      .then(setState)
      .catch((e) => {
        if (e?.status === 401) logout();
        else if (e?.status === 404) setError("Project not found.");
        else setError(e instanceof Error ? e.message : "Failed to load orchestration state.");
      });
  }

  function loadSnapshots() {
    if (!token || !projectId) return;
    listOrchestrationSnapshots(token, projectId)
      .then(setSnapshots)
      .catch((e) => {
        if (e?.status === 401) logout();
      });
  }

  async function handleGenerate(e: React.FormEvent) {
    e.preventDefault();
    if (!token || !projectId || !snapshotTitle.trim()) return;
    setLoading(true);
    setError("");
    try {
      const snap = await generateOrchestrationSnapshot(token, projectId, snapshotTitle.trim());
      setSelectedSnapshot(snap);
      setSnapshotTitle("");
      loadSnapshots();
      loadState();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Generation failed";
      setError(msg);
      if ((err as { status?: number })?.status === 401) logout();
    } finally {
      setLoading(false);
    }
  }

  async function handleViewSnapshot(id: string) {
    if (!token) return;
    try {
      const snap = await getOrchestrationSnapshot(token, id);
      setSelectedSnapshot(snap);
    } catch (err: unknown) {
      if ((err as { status?: number })?.status === 401) logout();
    }
  }

  async function handleAcknowledge(id: string) {
    if (!token) return;
    try {
      const snap = await acknowledgeOrchestrationSnapshot(token, id);
      setSelectedSnapshot(snap);
      loadSnapshots();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Acknowledge failed";
      setError(msg);
    }
  }

  async function handleArchive(id: string) {
    if (!token) return;
    try {
      const snap = await archiveOrchestrationSnapshot(token, id);
      setSelectedSnapshot(snap);
      loadSnapshots();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Archive failed";
      setError(msg);
    }
  }

  const stageLabel = (s: string) => s.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());

  return (
    <AppLayout breadcrumb="Orchestrator">
      <div className="sf-page-header">
        <h1>SDLC Orchestration</h1>
        <p className="sf-page-header-sub">Deterministic lifecycle state and orchestration snapshots.</p>
      </div>

      {error && <div className="sf-alert sf-alert-danger">{error}</div>}

      {/* Current State */}
      {state && (
        <>
          {/* Progress Bar */}
          <section style={{ marginBottom: 24 }}>
            <h2>Lifecycle Progress</h2>
            <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 8 }}>
              <div
                style={{
                  flex: 1,
                  height: 24,
                  background: "#e0e0e0",
                  borderRadius: 12,
                  overflow: "hidden",
                }}
              >
                <div
                  style={{
                    width: `${state.completion_percent}%`,
                    height: "100%",
                    background: state.gate_result === "release_ready" ? "#1b5e20" : "#1565c0",
                    borderRadius: 12,
                    transition: "width 0.3s",
                  }}
                />
              </div>
              <span>{state.completion_percent}%</span>
            </div>
          </section>

          {/* Current Stage Card */}
          <div className="sf-card sf-mb-4">
            <div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Current Stage</h2></div>
            <div className="sf-card-body">
            <p style={{ fontSize: "1.2em", fontWeight: "bold" }}>
              {stageLabel(state.current_stage)}
            </p>
            <p>
              Lifecycle: <span className={`sf-badge ${state.lifecycle_status === "approved" ? "sf-badge-success" : state.lifecycle_status === "rejected" || state.lifecycle_status === "failed" || state.lifecycle_status === "blocked" ? "sf-badge-danger" : "sf-badge-primary"}`}>{state.lifecycle_status}</span> &nbsp;
              <span className={`sf-badge ${state.gate_result === "can_continue" || state.gate_result === "release_ready" ? "sf-badge-success" : state.gate_result === "blocked" ? "sf-badge-danger" : "sf-badge-primary"}`}>gate: {state.gate_result}</span>
            </p>
            </div>
          </div>

          {/* Next Action Card */}
          {state.next_recommended_action && (
            <div className="sf-card sf-mb-4" style={{ borderColor: "var(--sf-primary)" }}>
              <div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Next Recommended Action</h2></div>
              <div className="sf-card-body">
              <p style={{ fontWeight: "bold" }}>{state.next_recommended_action.label}</p>
              <p>{state.next_recommended_action.description}</p>
              {state.next_recommended_action.security_notes.length > 0 && (
                <ul>
                  {state.next_recommended_action.security_notes.map((n, i) => (
                    <li key={i}>{n}</li>
                  ))}
                </ul>
              )}
              <Link to={state.next_recommended_action.target_route}>
                Go to {state.next_recommended_action.label} &rarr;
              </Link>
              </div>
            </div>
          )}

          {/* Stage Results Table */}
          <section style={{ marginBottom: 24 }}>
            <h2>Stage Results</h2>
            <table className="sf-table">
              <thead>
                <tr>
                  <th>Stage</th>
                  <th>Status</th>
                  <th>Gate</th>
                  <th>Artifact</th>
                  <th>Notes</th>
                </tr>
              </thead>
              <tbody>
                {state.stage_results.map((sr: StageResult) => (
                  <tr key={sr.stage}>
                    <td>{STAGE_LABELS[sr.stage] || sr.stage}</td>
                    <td>
                      <span className={`sf-badge ${sr.status === "approved" ? "sf-badge-success" : sr.status === "rejected" || sr.status === "failed" || sr.status === "blocked" ? "sf-badge-danger" : "sf-badge-primary"}`}>{sr.status}</span>
                    </td>
                    <td>{sr.gate_result || "\u2014"}</td>
                    <td>{sr.artifact_title || "\u2014"}</td>
                    <td>{sr.notes.length > 0 ? sr.notes.join("; ") : "\u2014"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>

          {/* Artifact Chain */}
          <section style={{ marginBottom: 24 }}>
            <h2>Canonical Artifact Chain</h2>
            <ul>
              {Object.entries(state.canonical_chain).map(([key, val]) => (
                <li key={key}>
                  <strong>{key.replace(/_/g, " ")}:</strong> {val || "—"}
                </li>
              ))}
            </ul>
          </section>

          {/* Available Actions */}
          {state.available_actions.length > 0 && (
            <section style={{ marginBottom: 24 }}>
              <h2>Available Actions</h2>
              {state.available_actions.map((a: ActionRec) => (
                <div key={a.action_type} style={{ marginBottom: 8, padding: 8, border: "1px solid #ccc", borderRadius: 4 }}>
                  <strong>{a.label}</strong>: {a.description}
                  {a.security_notes.length > 0 && (
                    <ul>{a.security_notes.map((n, i) => <li key={i}>{n}</li>)}</ul>
                  )}
                  <div><Link to={a.target_route}>Navigate &rarr;</Link></div>
                </div>
              ))}
            </section>
          )}

          {/* Blocked Actions */}
          {state.blocked_actions.length > 0 && (
            <section style={{ marginBottom: 24 }}>
              <h2>Blocked Actions</h2>
              {state.blocked_actions.map((a: ActionRec) => (
                <div key={a.action_type} style={{ marginBottom: 8, padding: 8, border: "1px solid #c62828", borderRadius: 4, background: "#ffebee" }}>
                  <strong>{a.label}</strong>: {a.description}
                  <div style={{ color: "#c62828", fontWeight: "bold" }}>
                    {a.blocked_reason}
                  </div>
                </div>
              ))}
            </section>
          )}

          {/* Security Gate Summary */}
          <section style={{ marginBottom: 24 }}>
            <h2>Security Gate Summary</h2>
            <p>
              <strong>Satisfied:</strong>{" "}
              {state.security_summary.security_gates_satisfied.length > 0
                ? state.security_summary.security_gates_satisfied.join(", ")
                : "None yet"}
            </p>
            <p>
              <strong>Pending:</strong>{" "}
              {state.security_summary.security_gates_pending.length > 0
                ? state.security_summary.security_gates_pending.join(", ")
                : "None"}
            </p>
            {state.security_summary.security_blockers.length > 0 && (
              <p style={{ color: "#c62828" }}>
                <strong>Blockers:</strong> {state.security_summary.security_blockers.join(", ")}
              </p>
            )}
          </section>
        </>
      )}

      {/* Generate Snapshot Form */}
      <div className="sf-card sf-mb-4">
        <div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Generate Orchestration Snapshot</h2></div>
        <div className="sf-card-body">
        <form onSubmit={handleGenerate}>
          <div className="sf-form-group">
            <label htmlFor="snapshot-title" className="sf-label">Snapshot Title</label>
            <input
              id="snapshot-title"
              type="text"
              value={snapshotTitle}
              onChange={(e) => setSnapshotTitle(e.target.value)}
              maxLength={300}
              required
              className="sf-input"
            />
          </div>
          <button type="submit" disabled={loading || !snapshotTitle.trim()} className="sf-btn sf-btn-primary">
            {loading ? "Generating..." : "Generate Snapshot"}
          </button>
        </form>
        </div>
      </div>

      {/* Snapshot List */}
      <section style={{ marginBottom: 24 }}>
        <h2>Orchestration Snapshots</h2>
        {snapshots.length === 0 && <div className="sf-empty"><div className="sf-empty-text">No snapshots yet.</div></div>}
        {snapshots.map((s) => (
          <div
            key={s.id}
            style={{
              marginBottom: 8,
              padding: 8,
              border: "1px solid #ccc",
              borderRadius: 4,
              cursor: "pointer",
            }}
            onClick={() => handleViewSnapshot(s.id)}
            role="button"
            tabIndex={0}
            onKeyDown={(e) => { if (e.key === "Enter") handleViewSnapshot(s.id); }}
          >
            <strong>{s.title}</strong> &mdash;{" "}
            <span className={`sf-badge ${s.status === "approved" ? "sf-badge-success" : s.status === "rejected" || s.status === "failed" || s.status === "blocked" ? "sf-badge-danger" : "sf-badge-primary"}`}>{s.status}</span> &nbsp;
            Stage: {stageLabel(s.current_stage)} &nbsp;
            <span className={`sf-badge ${s.gate_result === "can_continue" || s.gate_result === "release_ready" ? "sf-badge-success" : s.gate_result === "blocked" ? "sf-badge-danger" : "sf-badge-primary"}`}>gate: {s.gate_result}</span> &nbsp;
            {s.completion_percent}% complete &nbsp;
            <span style={{ fontSize: "0.8em", color: "#888" }}>
              {new Date(s.created_at).toLocaleString()}
            </span>
          </div>
        ))}
      </section>

      {/* Snapshot Detail */}
      {selectedSnapshot && (
        <div className="sf-card sf-mb-4" style={{ borderColor: "var(--sf-primary)" }}>
          <div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Snapshot Detail</h2></div>
          <div className="sf-card-body">
          <p><strong>Title:</strong> {selectedSnapshot.title}</p>
          <p><strong>Status:</strong> <span className={`sf-badge ${selectedSnapshot.status === "approved" ? "sf-badge-success" : selectedSnapshot.status === "rejected" || selectedSnapshot.status === "failed" || selectedSnapshot.status === "blocked" ? "sf-badge-danger" : "sf-badge-primary"}`}>{selectedSnapshot.status}</span></p>
          <p><strong>Stage:</strong> {stageLabel(selectedSnapshot.current_stage)}</p>
          <p><strong>Gate:</strong> <span className={`sf-badge ${selectedSnapshot.gate_result === "can_continue" || selectedSnapshot.gate_result === "release_ready" ? "sf-badge-success" : selectedSnapshot.gate_result === "blocked" ? "sf-badge-danger" : "sf-badge-primary"}`}>gate: {selectedSnapshot.gate_result}</span></p>
          <p><strong>Completion:</strong> {selectedSnapshot.completion_percent}%</p>
          <p><strong>LLM Provider:</strong> {selectedSnapshot.llm_provider}</p>
          <p><strong>Model:</strong> {selectedSnapshot.llm_model}</p>
          <p><strong>Created:</strong> {new Date(selectedSnapshot.created_at).toLocaleString()}</p>
          {selectedSnapshot.acknowledged_at && (
            <p><strong>Acknowledged:</strong> {new Date(selectedSnapshot.acknowledged_at).toLocaleString()}</p>
          )}
          {selectedSnapshot.archived_at && (
            <p><strong>Archived:</strong> {new Date(selectedSnapshot.archived_at).toLocaleString()}</p>
          )}
          {selectedSnapshot.error_message && (
            <div className="sf-alert sf-alert-danger"><strong>Error:</strong> {selectedSnapshot.error_message}</div>
          )}

          {/* Render output JSON if present */}
          {selectedSnapshot.output_json && (() => {
            try {
              const output = JSON.parse(selectedSnapshot.output_json);
              return (
                <>
                  {output.human_guidance && (
                    <div style={{ marginTop: 12 }}>
                      <h3>Human Guidance (LLM — advisory only, not authoritative)</h3>
                      <p><strong>Status:</strong> {output.human_guidance.plain_language_status}</p>
                      <p><strong>Why this is next:</strong> {output.human_guidance.why_this_is_next}</p>
                      {output.human_guidance.what_not_to_skip?.length > 0 && (
                        <div>
                          <strong>Do not skip:</strong>
                          <ul>{output.human_guidance.what_not_to_skip.map((s: string, i: number) => <li key={i}>{s}</li>)}</ul>
                        </div>
                      )}
                      {output.human_guidance.questions_for_human?.length > 0 && (
                        <div>
                          <strong>Questions:</strong>
                          <ul>{output.human_guidance.questions_for_human.map((s: string, i: number) => <li key={i}>{s}</li>)}</ul>
                        </div>
                      )}
                    </div>
                  )}
                  {output.risk_summary && (
                    <div style={{ marginTop: 12 }}>
                      <h3>Risk Summary</h3>
                      <p><strong>Overall Risk:</strong> {output.risk_summary.overall_risk}</p>
                      {output.risk_summary.risk_drivers?.length > 0 && (
                        <ul>{output.risk_summary.risk_drivers.map((s: string, i: number) => <li key={i}>{s}</li>)}</ul>
                      )}
                    </div>
                  )}
                </>
              );
            } catch {
              return <pre style={{ background: "var(--sf-bg)", padding: 12, borderRadius: "var(--sf-radius)", fontSize: "0.82rem", overflow: "auto" }}>{selectedSnapshot.output_json}</pre>;
            }
          })()}

          {/* Action buttons */}
          <div style={{ marginTop: 16, display: "flex", gap: 8 }}>
            {selectedSnapshot.status === "generated" && (
              <button onClick={() => handleAcknowledge(selectedSnapshot.id)} className="sf-btn sf-btn-primary">
                Acknowledge
              </button>
            )}
            {(selectedSnapshot.status === "generated" || selectedSnapshot.status === "acknowledged") && (
              <button onClick={() => handleArchive(selectedSnapshot.id)} className="sf-btn sf-btn-secondary">
                Archive
              </button>
            )}
          </div>
          </div>
        </div>
      )}
    </AppLayout>
  );
}
