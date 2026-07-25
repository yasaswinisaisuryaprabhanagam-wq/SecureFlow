import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { listTestPlans, TestPlanListItem } from "../api/testPlans";
import AppLayout from "../components/AppLayout";
import {
  generateSecurityTestPlan,
  listSecurityTestPlans,
  getSecurityTestPlan,
  approveSecurityTestPlan,
  rejectSecurityTestPlan,
  SecurityTestPlanListItem,
  SecurityTestPlanDetail,
} from "../api/securityTestPlans";

export default function SecurityTestPlansPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const { token, logout } = useAuth();
  const [testPlans, setTestPlans] = useState<TestPlanListItem[]>([]);
  const [plans, setPlans] = useState<SecurityTestPlanListItem[]>([]);
  const [selectedPlan, setSelectedPlan] = useState<SecurityTestPlanDetail | null>(null);
  const [selectedTestPlanId, setSelectedTestPlanId] = useState("");
  const [title, setTitle] = useState("");
  const [diffText, setDiffText] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!token || !projectId) return;
    listTestPlans(token, projectId).then((items) => {
      setTestPlans(items.filter((tp) => tp.status === "approved"));
    }).catch((e) => {
      if (e?.status === 401) logout();
    });
    loadPlans();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token, projectId]);

  function loadPlans() {
    if (!token || !projectId) return;
    listSecurityTestPlans(token, projectId).then(setPlans).catch((e) => {
      if (e?.status === 401) logout();
    });
  }

  async function handleGenerate(e: React.FormEvent) {
    e.preventDefault();
    if (!token || !selectedTestPlanId) return;
    setLoading(true);
    setError("");
    try {
      const plan = await generateSecurityTestPlan(token, selectedTestPlanId, title, diffText);
      setSelectedPlan(plan);
      loadPlans();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : String(err);
      if (typeof err === "object" && err !== null && "status" in err && (err as { status: number }).status === 401) logout();
      setError(msg);
    } finally {
      setLoading(false);
    }
  }

  async function handleViewPlan(planId: string) {
    if (!token) return;
    try {
      const plan = await getSecurityTestPlan(token, planId);
      setSelectedPlan(plan);
    } catch (err: unknown) {
      if (typeof err === "object" && err !== null && "status" in err && (err as { status: number }).status === 401) logout();
    }
  }

  async function handleApprove() {
    if (!token || !selectedPlan) return;
    try {
      const plan = await approveSecurityTestPlan(token, selectedPlan.id);
      setSelectedPlan(plan);
      loadPlans();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : String(err);
      setError(msg);
    }
  }

  async function handleReject() {
    if (!token || !selectedPlan) return;
    try {
      const plan = await rejectSecurityTestPlan(token, selectedPlan.id);
      setSelectedPlan(plan);
      loadPlans();
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : String(err);
      setError(msg);
    }
  }

  const output = selectedPlan?.output as Record<string, unknown> | null;

  return (
    <AppLayout breadcrumb="Security Tests">
      <div className="sf-page-header">
        <h1>Security Test Plans</h1>
        <p className="sf-page-header-sub">Generate and manage security test plans from approved test plans.</p>
      </div>

      {/* Generate Form */}
      <div className="sf-card sf-mb-4">
        <div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Generate Security Test Plan</h2></div>
        <div className="sf-card-body">
        <form onSubmit={handleGenerate}>
          <div className="sf-form-group">
            <label htmlFor="stp-test-plan" className="sf-label">Approved Test Plan</label>
            <select
              id="stp-test-plan"
              value={selectedTestPlanId}
              onChange={(e) => setSelectedTestPlanId(e.target.value)}
              required
              className="sf-select"
            >
              <option value="">-- Select approved test plan --</option>
              {testPlans.map((tp) => (
                <option key={tp.id} value={tp.id}>{tp.title} ({tp.status})</option>
              ))}
            </select>
          </div>
          <div className="sf-form-group">
            <label htmlFor="stp-title" className="sf-label">Security Test Plan Title</label>
            <input
              id="stp-title"
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              required
              maxLength={300}
              className="sf-input"
            />
          </div>
          <div className="sf-form-group">
            <label htmlFor="stp-diff" className="sf-label">Unified Diff (must match code review and test plan diff)</label>
            <textarea
              id="stp-diff"
              value={diffText}
              onChange={(e) => setDiffText(e.target.value)}
              required
              rows={10}
              className="sf-textarea sf-textarea-mono"
            />
          </div>
          <button type="submit" disabled={loading} className="sf-btn sf-btn-primary">
            {loading ? "Generating..." : "Generate Security Test Plan"}
          </button>
        </form>
        {error && <div className="sf-alert sf-alert-danger" role="alert">{error}</div>}
        </div>
      </div>

      {/* Plan List */}
      <h2>Security Test Plans</h2>
      {plans.length === 0 ? (
        <div className="sf-empty"><div className="sf-empty-text">No security test plans yet.</div></div>
      ) : (
        <table className="sf-table sf-table-clickable">
          <thead><tr><th>Title</th><th>Readiness</th><th>Gate</th><th>Status</th></tr></thead>
          <tbody>
            {plans.map((p) => (
              <tr key={p.id} onClick={() => handleViewPlan(p.id)}>
                <td>{p.title}</td>
                <td>
                  {p.readiness_result && <span className={`sf-badge ${p.readiness_result === "ready_for_security_test_authoring" ? "sf-badge-success" : p.readiness_result === "blocked" ? "sf-badge-danger" : "sf-badge-primary"}`}>{p.readiness_result.replace(/_/g, " ")}</span>}
                </td>
                <td>
                  {p.plan_gate_result && <span className={`sf-badge ${p.plan_gate_result === "ready" ? "sf-badge-success" : p.plan_gate_result === "blocked" ? "sf-badge-danger" : "sf-badge-primary"}`}>gate: {p.plan_gate_result.replace(/_/g, " ")}</span>}
                </td>
                <td>{p.status}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      {/* Plan Detail */}
      {selectedPlan && (
        <div className="sf-card sf-mb-4">
          <div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>{selectedPlan.title}</h2></div>
          <div className="sf-card-body">
          <p><strong>Status:</strong> {selectedPlan.status}</p>
          <p><strong>Readiness:</strong> {selectedPlan.readiness_result ? <span className={`sf-badge ${selectedPlan.readiness_result === "ready_for_security_test_authoring" ? "sf-badge-success" : selectedPlan.readiness_result === "blocked" ? "sf-badge-danger" : "sf-badge-primary"}`}>{selectedPlan.readiness_result.replace(/_/g, " ")}</span> : null}</p>
          <p><strong>Plan Gate:</strong> {selectedPlan.plan_gate_result ? <span className={`sf-badge ${selectedPlan.plan_gate_result === "ready" ? "sf-badge-success" : selectedPlan.plan_gate_result === "blocked" ? "sf-badge-danger" : "sf-badge-primary"}`}>gate: {selectedPlan.plan_gate_result.replace(/_/g, " ")}</span> : null}</p>
          <p><strong>Code Review Gate:</strong> {selectedPlan.code_review_gate_result || "N/A"}</p>
          <p><strong>Diff Hash:</strong> <code>{selectedPlan.diff_hash}</code></p>
          {selectedPlan.approved_at && <p style={{ color: "green" }}>Approved at: {new Date(selectedPlan.approved_at).toLocaleString()}</p>}
          {selectedPlan.rejected_at && <p style={{ color: "orange" }}>Rejected at: {new Date(selectedPlan.rejected_at).toLocaleString()}</p>}
          {selectedPlan.error_message && <div className="sf-alert sf-alert-danger">Error: {selectedPlan.error_message}</div>}

          {/* Approve/Reject */}
          {selectedPlan.status === "generated" && (
            <div style={{ marginBottom: 16 }}>
              {selectedPlan.plan_gate_result === "ready" &&
                (selectedPlan.readiness_result === "ready_for_security_test_authoring" || selectedPlan.readiness_result === "conditional_ready") && (
                <button onClick={handleApprove} className="sf-btn sf-btn-success" style={{ marginRight: 8 }}>Approve</button>
              )}
              <button onClick={handleReject} className="sf-btn sf-btn-danger">Reject</button>
            </div>
          )}

          {/* Diff Summary */}
          {selectedPlan.diff_summary && (
            <div style={{ marginBottom: 16 }}>
              <h3>Diff Summary</h3>
              <pre style={{ background: "var(--sf-bg)", padding: 12, borderRadius: "var(--sf-radius)", fontSize: "0.82rem", overflow: "auto" }}>
                {JSON.stringify(selectedPlan.diff_summary, null, 2)}
              </pre>
            </div>
          )}

          {/* Security Focus */}
          {selectedPlan.security_focus && (
            <div style={{ marginBottom: 16 }}>
              <h3>Security Focus</h3>
              <pre style={{ background: "var(--sf-bg)", padding: 12, borderRadius: "var(--sf-radius)", fontSize: "0.82rem", overflow: "auto" }}>
                {JSON.stringify(selectedPlan.security_focus, null, 2)}
              </pre>
            </div>
          )}

          {/* Output sections */}
          {output && (() => {
            const o = output as Record<string, any>;
            return (
            <div>
              <h3>Security Test Plan Output</h3>
              <p><em>{String(o.summary || "")}</em></p>

              {/* Gap Findings */}
              {Array.isArray(o.gap_findings) && o.gap_findings.length > 0 && (
                <div style={{ marginBottom: 16 }}>
                  <h4>Gap Findings</h4>
                  <ul>
                    {o.gap_findings.map((g: any, i: number) => (
                      <li key={i}>
                        <strong>{String(g.id)}</strong> [{String(g.severity)}] {String(g.title)} — {String(g.category)}
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Security Test Suites */}
              {Array.isArray(o.security_test_suites) && o.security_test_suites.length > 0 && (
                <div style={{ marginBottom: 16 }}>
                  <h4>Security Test Suites</h4>
                  {o.security_test_suites.map((suite: any, i: number) => (
                    <div key={i} style={{ marginBottom: 12, borderLeft: "3px solid #0066cc", paddingLeft: 12 }}>
                      <strong>{String(suite.id)} — {String(suite.name)}</strong> [{String(suite.type)}] Priority: {String(suite.priority)}
                      <p>{String(suite.description)}</p>
                      {Array.isArray(suite.test_cases) && suite.test_cases.map((tc: any, j: number) => (
                        <div key={j} style={{ marginLeft: 16, marginBottom: 8 }}>
                          <strong>{String(tc.id)}</strong>: {String(tc.title)}<br />
                          <em>{String(tc.scenario)}</em>
                        </div>
                      ))}
                    </div>
                  ))}
                </div>
              )}

              {/* Authentication Test Plan */}
              {o.authentication_test_plan && (
                <div style={{ marginBottom: 16 }}>
                  <h4>Authentication Tests</h4>
                  <pre style={{ background: "var(--sf-bg)", padding: 12, borderRadius: "var(--sf-radius)", fontSize: "0.82rem", overflow: "auto" }}>
                    {JSON.stringify(o.authentication_test_plan, null, 2)}
                  </pre>
                </div>
              )}

              {/* Authorization Test Plan */}
              {o.authorization_test_plan && (
                <div style={{ marginBottom: 16 }}>
                  <h4>Authorization Tests</h4>
                  <pre style={{ background: "var(--sf-bg)", padding: 12, borderRadius: "var(--sf-radius)", fontSize: "0.82rem", overflow: "auto" }}>
                    {JSON.stringify(o.authorization_test_plan, null, 2)}
                  </pre>
                </div>
              )}

              {/* Input Validation */}
              {o.input_validation_test_plan && (
                <div style={{ marginBottom: 16 }}>
                  <h4>Input Validation Tests</h4>
                  <pre style={{ background: "var(--sf-bg)", padding: 12, borderRadius: "var(--sf-radius)", fontSize: "0.82rem", overflow: "auto" }}>
                    {JSON.stringify(o.input_validation_test_plan, null, 2)}
                  </pre>
                </div>
              )}

              {/* Audit Logging */}
              {o.audit_logging_test_plan && (
                <div style={{ marginBottom: 16 }}>
                  <h4>Audit Logging Tests</h4>
                  <pre style={{ background: "var(--sf-bg)", padding: 12, borderRadius: "var(--sf-radius)", fontSize: "0.82rem", overflow: "auto" }}>
                    {JSON.stringify(o.audit_logging_test_plan, null, 2)}
                  </pre>
                </div>
              )}

              {/* Secrets/Config */}
              {o.secrets_and_config_test_plan && (
                <div style={{ marginBottom: 16 }}>
                  <h4>Secrets &amp; Config Tests</h4>
                  <pre style={{ background: "var(--sf-bg)", padding: 12, borderRadius: "var(--sf-radius)", fontSize: "0.82rem", overflow: "auto" }}>
                    {JSON.stringify(o.secrets_and_config_test_plan, null, 2)}
                  </pre>
                </div>
              )}

              {/* Dependency Security */}
              {o.dependency_security_test_plan && (
                <div style={{ marginBottom: 16 }}>
                  <h4>Dependency Security</h4>
                  <pre style={{ background: "var(--sf-bg)", padding: 12, borderRadius: "var(--sf-radius)", fontSize: "0.82rem", overflow: "auto" }}>
                    {JSON.stringify(o.dependency_security_test_plan, null, 2)}
                  </pre>
                </div>
              )}

              {/* API Security */}
              {o.api_security_test_plan && (
                <div style={{ marginBottom: 16 }}>
                  <h4>API Security Tests</h4>
                  <pre style={{ background: "var(--sf-bg)", padding: 12, borderRadius: "var(--sf-radius)", fontSize: "0.82rem", overflow: "auto" }}>
                    {JSON.stringify(o.api_security_test_plan, null, 2)}
                  </pre>
                </div>
              )}

              {/* Privacy */}
              {o.privacy_test_plan && (
                <div style={{ marginBottom: 16 }}>
                  <h4>Privacy Tests</h4>
                  <pre style={{ background: "var(--sf-bg)", padding: 12, borderRadius: "var(--sf-radius)", fontSize: "0.82rem", overflow: "auto" }}>
                    {JSON.stringify(o.privacy_test_plan, null, 2)}
                  </pre>
                </div>
              )}

              {/* Deployment Security */}
              {o.deployment_security_checks && (
                <div style={{ marginBottom: 16 }}>
                  <h4>Deployment Security Checks</h4>
                  <pre style={{ background: "var(--sf-bg)", padding: 12, borderRadius: "var(--sf-radius)", fontSize: "0.82rem", overflow: "auto" }}>
                    {JSON.stringify(o.deployment_security_checks, null, 2)}
                  </pre>
                </div>
              )}

              {/* Abuse Cases */}
              {Array.isArray(o.abuse_cases) && o.abuse_cases.length > 0 && (
                <div style={{ marginBottom: 16 }}>
                  <h4>Abuse Cases</h4>
                  {o.abuse_cases.map((ac: any, i: number) => (
                    <div key={i} style={{ marginBottom: 8, borderLeft: "3px solid #dc3545", paddingLeft: 12 }}>
                      <strong>{String(ac.id)} — {String(ac.title)}</strong> [Priority: {String(ac.priority)}]<br />
                      <em>Attacker goal:</em> {String(ac.attacker_goal)}<br />
                      <em>Expected control:</em> {String(ac.expected_control)}
                    </div>
                  ))}
                </div>
              )}

              {/* Recommended Security Commands */}
              {Array.isArray(o.recommended_security_commands) && o.recommended_security_commands.length > 0 && (
                <div style={{ marginBottom: 16 }}>
                  <h4>Recommended Security Commands (suggestions only)</h4>
                  <ul>
                    {o.recommended_security_commands.map((cmd: any, i: number) => (
                      <li key={i}><code>{String(cmd.command)}</code> — {String(cmd.purpose)}</li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Traceability Matrix */}
              {Array.isArray(o.traceability_matrix) && o.traceability_matrix.length > 0 && (
                <div style={{ marginBottom: 16 }}>
                  <h4>Traceability Matrix</h4>
                  <table className="sf-table" style={{ fontSize: "0.85em" }}>
                    <thead>
                      <tr>
                        <th>Source</th>
                        <th>Reference</th>
                        <th>Test Cases</th>
                        <th>Coverage</th>
                      </tr>
                    </thead>
                    <tbody>
                      {o.traceability_matrix.map((t: any, i: number) => (
                        <tr key={i}>
                          <td>{String(t.source)}</td>
                          <td>{String(t.source_ref)}</td>
                          <td>{Array.isArray(t.security_test_case_ids) ? t.security_test_case_ids.join(", ") : ""}</td>
                          <td>{String(t.coverage_status)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              {/* Manual Security Validation */}
              {Array.isArray(o.manual_security_validation) && o.manual_security_validation.length > 0 && (
                <div style={{ marginBottom: 16 }}>
                  <h4>Manual Security Validation</h4>
                  {o.manual_security_validation.map((m: any, i: number) => (
                    <div key={i} style={{ marginBottom: 8 }}>
                      <strong>{String(m.id)} — {String(m.title)}</strong>
                      <ol>{Array.isArray(m.steps) && m.steps.map((s: any, j: number) => <li key={j}>{String(s)}</li>)}</ol>
                      <em>Expected: {String(m.expected_result)}</em>
                    </div>
                  ))}
                </div>
              )}

              {/* Raw Output */}
              <details style={{ marginTop: 16 }}>
                <summary>Raw Output JSON</summary>
                <pre style={{ background: "var(--sf-bg)", padding: 12, borderRadius: "var(--sf-radius)", fontSize: "0.82rem", overflow: "auto", maxHeight: 400 }}>
                  {JSON.stringify(o, null, 2)}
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
