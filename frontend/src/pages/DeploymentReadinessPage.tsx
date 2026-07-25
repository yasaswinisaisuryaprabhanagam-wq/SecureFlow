import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { listSecurityTestPlans, SecurityTestPlanListItem } from "../api/securityTestPlans";
import AppLayout from "../components/AppLayout";
import {
  generateDeploymentReadiness,
  listDeploymentReadiness,
  getDeploymentReadiness,
  approveDeploymentReadiness,
  rejectDeploymentReadiness,
  DeploymentReadinessListItem,
  DeploymentReadinessDetail,
} from "../api/deploymentReadiness";

export default function DeploymentReadinessPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const { token, logout } = useAuth();
  const [securityTestPlans, setSecurityTestPlans] = useState<SecurityTestPlanListItem[]>([]);
  const [artifacts, setArtifacts] = useState<DeploymentReadinessListItem[]>([]);
  const [selectedArtifact, setSelectedArtifact] = useState<DeploymentReadinessDetail | null>(null);
  const [selectedStpId, setSelectedStpId] = useState("");
  const [title, setTitle] = useState("");
  const [targetEnvironment, setTargetEnvironment] = useState("staging");
  const [releaseNotes, setReleaseNotes] = useState("");
  const [diffText, setDiffText] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!token || !projectId) return;
    listSecurityTestPlans(token, projectId).then((items) => {
      setSecurityTestPlans(items.filter((stp) => stp.status === "approved"));
    }).catch((e) => {
      if (e?.status === 401) logout();
    });
    loadArtifacts();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token, projectId]);

  function loadArtifacts() {
    if (!token || !projectId) return;
    listDeploymentReadiness(token, projectId).then(setArtifacts).catch((e) => {
      if (e?.status === 401) logout();
    });
  }

  async function handleGenerate(e: React.FormEvent) {
    e.preventDefault();
    if (!token || !selectedStpId) return;
    setLoading(true);
    setError("");
    try {
      const artifact = await generateDeploymentReadiness(token, selectedStpId, title, targetEnvironment, releaseNotes, diffText);
      setSelectedArtifact(artifact);
      loadArtifacts();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : String(err);
      if (typeof err === "object" && err !== null && "status" in err && (err as { status: number }).status === 401) logout();
      setError(msg);
    } finally {
      setLoading(false);
    }
  }

  async function handleViewArtifact(artifactId: string) {
    if (!token) return;
    try {
      const artifact = await getDeploymentReadiness(token, artifactId);
      setSelectedArtifact(artifact);
    } catch (err: unknown) {
      if (typeof err === "object" && err !== null && "status" in err && (err as { status: number }).status === 401) logout();
    }
  }

  async function handleApprove() {
    if (!token || !selectedArtifact) return;
    try {
      const artifact = await approveDeploymentReadiness(token, selectedArtifact.id);
      setSelectedArtifact(artifact);
      loadArtifacts();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : String(err);
      setError(msg);
    }
  }

  async function handleReject() {
    if (!token || !selectedArtifact) return;
    try {
      const artifact = await rejectDeploymentReadiness(token, selectedArtifact.id);
      setSelectedArtifact(artifact);
      loadArtifacts();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : String(err);
      setError(msg);
    }
  }

  const output = selectedArtifact?.output as Record<string, unknown> | null;

  return (
    <AppLayout breadcrumb="Deployment Readiness">
      <div className="sf-page-header">
        <h1>Deployment Readiness</h1>
        <p className="sf-page-header-sub">Generate and manage deployment readiness assessments from approved security test plans.</p>
      </div>

      {/* Generate Form */}
      <div className="sf-card sf-mb-4">
        <div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Generate Deployment Readiness</h2></div>
        <div className="sf-card-body">
        <form onSubmit={handleGenerate}>
          <div className="sf-form-group">
            <label htmlFor="dr-stp" className="sf-label">Approved Security Test Plan</label>
            <select
              id="dr-stp"
              value={selectedStpId}
              onChange={(e) => setSelectedStpId(e.target.value)}
              required
              className="sf-select"
            >
              <option value="">-- Select approved security test plan --</option>
              {securityTestPlans.map((stp) => (
                <option key={stp.id} value={stp.id}>{stp.title} ({stp.status})</option>
              ))}
            </select>
          </div>
          <div className="sf-form-group">
            <label htmlFor="dr-title" className="sf-label">Deployment Readiness Title</label>
            <input
              id="dr-title"
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              required
              maxLength={300}
              className="sf-input"
            />
          </div>
          <div className="sf-form-group">
            <label htmlFor="dr-env" className="sf-label">Target Environment</label>
            <select
              id="dr-env"
              value={targetEnvironment}
              onChange={(e) => setTargetEnvironment(e.target.value)}
              className="sf-select"
            >
              <option value="local">Local</option>
              <option value="development">Development</option>
              <option value="staging">Staging</option>
              <option value="production">Production</option>
              <option value="unknown">Unknown</option>
            </select>
          </div>
          <div className="sf-form-group">
            <label htmlFor="dr-notes" className="sf-label">Release Notes (optional)</label>
            <textarea
              id="dr-notes"
              value={releaseNotes}
              onChange={(e) => setReleaseNotes(e.target.value)}
              rows={3}
              maxLength={5000}
              className="sf-textarea"
            />
          </div>
          <div className="sf-form-group">
            <label htmlFor="dr-diff" className="sf-label">Unified Diff (must match prior artifacts)</label>
            <textarea
              id="dr-diff"
              value={diffText}
              onChange={(e) => setDiffText(e.target.value)}
              required
              rows={10}
              className="sf-textarea sf-textarea-mono"
            />
          </div>
          <button type="submit" disabled={loading} className="sf-btn sf-btn-primary">
            {loading ? "Generating..." : "Generate Deployment Readiness"}
          </button>
        </form>
        {error && <div className="sf-alert sf-alert-danger" role="alert">{error}</div>}
        </div>
      </div>

      {/* Artifact List */}
      <h2>Deployment Readiness Artifacts</h2>
      {artifacts.length === 0 ? (
        <div className="sf-empty"><div className="sf-empty-text">No deployment readiness artifacts yet.</div></div>
      ) : (
        <table className="sf-table sf-table-clickable">
          <thead><tr><th>Title</th><th>Readiness</th><th>Gate</th><th>Status</th><th>Environment</th></tr></thead>
          <tbody>
            {artifacts.map((a) => (
              <tr key={a.id} onClick={() => handleViewArtifact(a.id)}>
                <td>{a.title}</td>
                <td>
                  {a.readiness_result && <span className={`sf-badge ${a.readiness_result === "ready_for_release_preparation" ? "sf-badge-success" : a.readiness_result === "blocked" ? "sf-badge-danger" : "sf-badge-primary"}`}>{a.readiness_result.replace(/_/g, " ")}</span>}
                </td>
                <td>
                  {a.deployment_gate_result && <span className={`sf-badge ${a.deployment_gate_result === "ready" ? "sf-badge-success" : a.deployment_gate_result === "blocked" ? "sf-badge-danger" : "sf-badge-primary"}`}>gate: {a.deployment_gate_result}</span>}
                </td>
                <td>{a.status}</td>
                <td>{a.target_environment || "\u2014"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      {/* Artifact Detail */}
      {selectedArtifact && (
        <div className="sf-card sf-mb-4">
          <div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>{selectedArtifact.title}</h2></div>
          <div className="sf-card-body">
          <p><strong>Status:</strong> {selectedArtifact.status}</p>
          <p><strong>Readiness:</strong> {selectedArtifact.readiness_result ? <span className={`sf-badge ${selectedArtifact.readiness_result === "ready_for_release_preparation" ? "sf-badge-success" : selectedArtifact.readiness_result === "blocked" ? "sf-badge-danger" : "sf-badge-primary"}`}>{selectedArtifact.readiness_result.replace(/_/g, " ")}</span> : null}</p>
          <p><strong>Deployment Gate:</strong> {selectedArtifact.deployment_gate_result ? <span className={`sf-badge ${selectedArtifact.deployment_gate_result === "ready" ? "sf-badge-success" : selectedArtifact.deployment_gate_result === "blocked" ? "sf-badge-danger" : "sf-badge-primary"}`}>gate: {selectedArtifact.deployment_gate_result}</span> : null}</p>
          <p><strong>Code Review Gate:</strong> {selectedArtifact.code_review_gate_result || "N/A"}</p>
          <p><strong>Security Test Plan Gate:</strong> {selectedArtifact.security_test_plan_gate_result || "N/A"}</p>
          <p><strong>Target Environment:</strong> {selectedArtifact.target_environment || "N/A"}</p>
          <p><strong>Diff Hash:</strong> <code>{selectedArtifact.diff_hash}</code></p>
          {selectedArtifact.approved_at && <p style={{ color: "green" }}>Approved at: {new Date(selectedArtifact.approved_at).toLocaleString()}</p>}
          {selectedArtifact.rejected_at && <p style={{ color: "orange" }}>Rejected at: {new Date(selectedArtifact.rejected_at).toLocaleString()}</p>}
          {selectedArtifact.error_message && <div className="sf-alert sf-alert-danger">Error: {selectedArtifact.error_message}</div>}

          {/* Approve/Reject */}
          {selectedArtifact.status === "generated" && (
            <div style={{ marginBottom: 16 }}>
              {selectedArtifact.deployment_gate_result === "ready" &&
                (selectedArtifact.readiness_result === "ready_for_release_preparation" || selectedArtifact.readiness_result === "conditional_ready") && (
                <button onClick={handleApprove} className="sf-btn sf-btn-success" style={{ marginRight: 8 }}>Approve</button>
              )}
              <button onClick={handleReject} className="sf-btn sf-btn-danger">Reject</button>
            </div>
          )}

          {/* Diff Summary */}
          {selectedArtifact.diff_summary && (
            <div style={{ marginBottom: 16 }}>
              <h3>Diff Summary</h3>
              <pre style={{ background: "var(--sf-bg)", padding: 12, borderRadius: "var(--sf-radius)", fontSize: "0.82rem", overflow: "auto" }}>
                {JSON.stringify(selectedArtifact.diff_summary, null, 2)}
              </pre>
            </div>
          )}

          {/* Deployment Focus */}
          {selectedArtifact.deployment_focus && (
            <div style={{ marginBottom: 16 }}>
              <h3>Deployment Focus</h3>
              <pre style={{ background: "var(--sf-bg)", padding: 12, borderRadius: "var(--sf-radius)", fontSize: "0.82rem", overflow: "auto" }}>
                {JSON.stringify(selectedArtifact.deployment_focus, null, 2)}
              </pre>
            </div>
          )}

          {/* Output sections */}
          {output && (() => {
            const o = output as Record<string, any>;
            return (
            <div>
              <h3>Deployment Readiness Output</h3>
              <p><em>{String(o.summary || "")}</em></p>

              {/* Readiness Findings */}
              {Array.isArray(o.readiness_findings) && o.readiness_findings.length > 0 && (
                <div style={{ marginBottom: 16 }}>
                  <h4>Readiness Findings</h4>
                  <ul>
                    {o.readiness_findings.map((f: any, i: number) => (
                      <li key={i}>
                        <strong>{String(f.id)}</strong> [{String(f.severity)}] {String(f.title)} — {String(f.category)}
                        {f.required_before_deployment && <span style={{ color: "red" }}> (Required)</span>}
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Release Checklist */}
              {Array.isArray(o.release_checklist) && o.release_checklist.length > 0 && (
                <div style={{ marginBottom: 16 }}>
                  <h4>Release Checklist</h4>
                  <ul>
                    {o.release_checklist.map((item: any, i: number) => (
                      <li key={i}>
                        <strong>{String(item.id)}</strong>: {String(item.title)} [{String(item.category)}]
                        {item.required && <span style={{ color: "red" }}> (Required)</span>}
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Deployment Sequence */}
              {Array.isArray(o.deployment_sequence) && o.deployment_sequence.length > 0 && (
                <div style={{ marginBottom: 16 }}>
                  <h4>Deployment Sequence (Recommended steps — not executed)</h4>
                  {o.deployment_sequence.map((step: any, i: number) => (
                    <div key={i} style={{ marginBottom: 12, borderLeft: "3px solid #28a745", paddingLeft: 12 }}>
                      <strong>Step {String(step.step)}: {String(step.title)}</strong> [{String(step.manual_or_automated)}]
                      <p>{String(step.description)}</p>
                    </div>
                  ))}
                </div>
              )}

              {/* Rollback Plan */}
              {o.rollback_plan && (
                <div style={{ marginBottom: 16 }}>
                  <h4>Rollback Plan</h4>
                  <pre style={{ background: "var(--sf-bg)", padding: 12, borderRadius: "var(--sf-radius)", fontSize: "0.82rem", overflow: "auto" }}>
                    {JSON.stringify(o.rollback_plan, null, 2)}
                  </pre>
                </div>
              )}

              {/* Validation Plan */}
              {o.validation_plan && (
                <div style={{ marginBottom: 16 }}>
                  <h4>Validation Plan (Suggested — not executed)</h4>
                  <pre style={{ background: "var(--sf-bg)", padding: 12, borderRadius: "var(--sf-radius)", fontSize: "0.82rem", overflow: "auto" }}>
                    {JSON.stringify(o.validation_plan, null, 2)}
                  </pre>
                </div>
              )}

              {/* Environment Configuration */}
              {o.environment_configuration && (
                <div style={{ marginBottom: 16 }}>
                  <h4>Environment Configuration</h4>
                  <pre style={{ background: "var(--sf-bg)", padding: 12, borderRadius: "var(--sf-radius)", fontSize: "0.82rem", overflow: "auto" }}>
                    {JSON.stringify(o.environment_configuration, null, 2)}
                  </pre>
                </div>
              )}

              {/* Monitoring & Operations */}
              {o.monitoring_and_operations && (
                <div style={{ marginBottom: 16 }}>
                  <h4>Monitoring & Operations</h4>
                  <pre style={{ background: "var(--sf-bg)", padding: 12, borderRadius: "var(--sf-radius)", fontSize: "0.82rem", overflow: "auto" }}>
                    {JSON.stringify(o.monitoring_and_operations, null, 2)}
                  </pre>
                </div>
              )}

              {/* Approval Requirements */}
              {o.approval_requirements && (
                <div style={{ marginBottom: 16 }}>
                  <h4>Approval Requirements</h4>
                  <pre style={{ background: "var(--sf-bg)", padding: 12, borderRadius: "var(--sf-radius)", fontSize: "0.82rem", overflow: "auto" }}>
                    {JSON.stringify(o.approval_requirements, null, 2)}
                  </pre>
                </div>
              )}

              {/* Human Review Notes */}
              {Array.isArray(o.human_review_notes) && o.human_review_notes.length > 0 && (
                <div style={{ marginBottom: 16 }}>
                  <h4>Human Review Notes</h4>
                  <ul>{o.human_review_notes.map((n: string, i: number) => <li key={i}>{n}</li>)}</ul>
                </div>
              )}

              {/* Full JSON */}
              <details>
                <summary>Full JSON Output</summary>
                <pre style={{ background: "var(--sf-bg)", padding: 12, borderRadius: "var(--sf-radius)", fontSize: "0.82rem", overflow: "auto", maxHeight: 600 }}>
                  {JSON.stringify(output, null, 2)}
                </pre>
              </details>
            </div>
            );
          })()}
          </div>
        </div>
      )}
    </AppLayout>
  );
}
