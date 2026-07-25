import { useState, useEffect } from "react";
import { useParams } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { ApiError } from "../api/client";
import {
  listCodeReviews,
  type CodeReviewListItem,
} from "../api/codeReviews";
import AppLayout from "../components/AppLayout";
import {
  generateTestPlan,
  listTestPlans,
  getTestPlan,
  approveTestPlan,
  rejectTestPlan,
  type TestPlanListItem,
  type TestPlanDetail,
} from "../api/testPlans";

export default function TestPlansPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const { token, logout } = useAuth();

  const [approvedReviews, setApprovedReviews] = useState<CodeReviewListItem[]>([]);
  const [plans, setPlans] = useState<TestPlanListItem[]>([]);
  const [selectedPlan, setSelectedPlan] = useState<TestPlanDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState("");

  const [title, setTitle] = useState("");
  const [selectedReviewId, setSelectedReviewId] = useState("");
  const [diffText, setDiffText] = useState("");

  const loadData = async () => {
    if (!token || !projectId) return;
    try {
      const [reviews, tps] = await Promise.all([
        listCodeReviews(token, projectId),
        listTestPlans(token, projectId),
      ]);
      setApprovedReviews(reviews.filter((r) => r.status === "approved" && r.gate_result === "pass"));
      setPlans(tps);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) { logout(); return; }
      setError("Failed to load data");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { loadData(); }, [token, projectId]);

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token || !selectedReviewId || !title.trim() || !diffText.trim()) return;
    setGenerating(true);
    setError("");
    try {
      const plan = await generateTestPlan(token, selectedReviewId, title.trim(), diffText);
      setSelectedPlan(plan);
      setTitle("");
      setDiffText("");
      await loadData();
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) { logout(); return; }
      setError(err instanceof ApiError ? err.message : "Generation failed");
    } finally {
      setGenerating(false);
    }
  };

  const handleViewPlan = async (planId: string) => {
    if (!token) return;
    try {
      const detail = await getTestPlan(token, planId);
      setSelectedPlan(detail);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) { logout(); return; }
      setError("Failed to load test plan");
    }
  };

  const handleApprove = async () => {
    if (!token || !selectedPlan) return;
    try {
      const updated = await approveTestPlan(token, selectedPlan.id);
      setSelectedPlan(updated);
      await loadData();
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) { logout(); return; }
      setError(err instanceof ApiError ? err.message : "Approve failed");
    }
  };

  const handleReject = async () => {
    if (!token || !selectedPlan) return;
    try {
      const updated = await rejectTestPlan(token, selectedPlan.id);
      setSelectedPlan(updated);
      await loadData();
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) { logout(); return; }
      setError(err instanceof ApiError ? err.message : "Reject failed");
    }
  };

  if (loading) return <AppLayout><div className="sf-loading-page"><div className="sf-spinner" />Loading...</div></AppLayout>;

  const output = selectedPlan?.output as Record<string, unknown> | null;

  return (
    <AppLayout breadcrumb="Test Plans">
      <div className="sf-page-header">
        <h1>Test Plans</h1>
        <p className="sf-page-header-sub">Generate and manage test plans from approved code reviews.</p>
      </div>
      {error && <div className="sf-alert sf-alert-danger" role="alert">{error}</div>}

      {/* Generate Form */}
      <div className="sf-card sf-mb-4">
        <div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Generate Test Plan</h2></div>
        <div className="sf-card-body">
        <form onSubmit={handleGenerate}>
          <div className="sf-form-group">
            <label htmlFor="tp-review" className="sf-label">Approved Code Review (gate=pass)</label>
            <select
              id="tp-review"
              value={selectedReviewId}
              onChange={(e) => setSelectedReviewId(e.target.value)}
              required
              className="sf-select"
            >
              <option value="">-- Select --</option>
              {approvedReviews.map((r) => (
                <option key={r.id} value={r.id}>{r.title} (gate: {r.gate_result})</option>
              ))}
            </select>
          </div>
          <div className="sf-form-group">
            <label htmlFor="tp-title" className="sf-label">Test Plan Title</label>
            <input
              id="tp-title"
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              required
              minLength={1}
              className="sf-input"
            />
          </div>
          <div className="sf-form-group">
            <label htmlFor="tp-diff" className="sf-label">Unified Diff (must match code review diff)</label>
            <textarea
              id="tp-diff"
              value={diffText}
              onChange={(e) => setDiffText(e.target.value)}
              required
              rows={12}
              className="sf-textarea sf-textarea-mono"
              placeholder="Paste the same unified diff that was reviewed..."
            />
          </div>
          <button type="submit" disabled={generating || !selectedReviewId || !title.trim() || !diffText.trim()} className="sf-btn sf-btn-primary">
            {generating ? "Generating..." : "Generate Test Plan"}
          </button>
        </form>
        </div>
      </div>

      {/* List */}
      <h2>Test Plans</h2>
      {plans.length === 0 ? (
        <div className="sf-empty"><div className="sf-empty-text">No test plans yet.</div></div>
      ) : (
        <table className="sf-table sf-table-clickable">
          <thead><tr><th>Title</th><th>Readiness</th><th>Status</th></tr></thead>
          <tbody>
            {plans.map((p) => (
              <tr key={p.id} onClick={() => handleViewPlan(p.id)}>
                <td>{p.title}</td>
                <td>
                  {p.readiness_result && <span className={`sf-badge ${p.readiness_result === "ready_for_test_authoring" ? "sf-badge-success" : p.readiness_result === "blocked" ? "sf-badge-danger" : "sf-badge-primary"}`}>{p.readiness_result.replace(/_/g, " ")}</span>}
                </td>
                <td>{p.status}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      {/* Detail */}
      {selectedPlan && (
        <div className="sf-card sf-mb-4">
          <div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>{selectedPlan.title}</h2></div>
          <div className="sf-card-body">
          <p><strong>Status:</strong> {selectedPlan.status}</p>
          <p><strong>Readiness:</strong> {selectedPlan.readiness_result ? <span className={`sf-badge ${selectedPlan.readiness_result === "ready_for_test_authoring" ? "sf-badge-success" : selectedPlan.readiness_result === "blocked" ? "sf-badge-danger" : "sf-badge-primary"}`}>{selectedPlan.readiness_result.replace(/_/g, " ")}</span> : null}</p>
          <p><strong>Code Review Gate:</strong> {selectedPlan.code_review_gate_result || "N/A"}</p>
          {selectedPlan.diff_hash && <p><strong>Diff Hash:</strong> <code style={{ fontSize: "0.8em" }}>{selectedPlan.diff_hash}</code></p>}
          <p><small>Provider: {selectedPlan.llm_provider} | Model: {selectedPlan.llm_model} | Prompt: {selectedPlan.prompt_version}</small></p>

          {selectedPlan.error_message && (
            <div className="sf-alert sf-alert-danger"><strong>Error:</strong> {selectedPlan.error_message}</div>
          )}

          {selectedPlan.status === "generated" && (
            <div style={{ margin: "12px 0", display: "flex", gap: 8 }}>
              {(selectedPlan.readiness_result === "ready_for_test_authoring" || selectedPlan.readiness_result === "conditional_ready") && (
                <button onClick={handleApprove} className="sf-btn sf-btn-success">Approve</button>
              )}
              <button onClick={handleReject} className="sf-btn sf-btn-danger">Reject</button>
              {selectedPlan.readiness_result !== "ready_for_test_authoring" && selectedPlan.readiness_result !== "conditional_ready" && (
                <span style={{ fontSize: "0.85em", color: "#666", alignSelf: "center" }}>
                  (Approval requires readiness: ready_for_test_authoring or conditional_ready)
                </span>
              )}
            </div>
          )}
          {selectedPlan.approved_at && <p style={{ color: "green" }}>Approved at: {new Date(selectedPlan.approved_at).toLocaleString()}</p>}
          {selectedPlan.rejected_at && <p style={{ color: "orange" }}>Rejected at: {new Date(selectedPlan.rejected_at).toLocaleString()}</p>}

          {/* Diff Summary */}
          {selectedPlan.diff_summary && (
            <div style={{ marginTop: 16 }}>
              <h3>Diff Summary</h3>
              <pre style={{ background: "var(--sf-bg)", padding: 12, borderRadius: "var(--sf-radius)", fontSize: "0.82rem", overflow: "auto" }}>
                {JSON.stringify(selectedPlan.diff_summary, null, 2)}
              </pre>
            </div>
          )}

          {output && (
            <div style={{ marginTop: 16 }}>
              {!!output.summary && <div style={{ marginBottom: 16 }}><h3>Summary</h3><p>{String(output.summary)}</p></div>}

              {!!output.test_readiness_summary && (
                <div style={{ marginBottom: 16 }}>
                  <h3>Test Readiness</h3>
                  <p><strong>Status:</strong> {String((output.test_readiness_summary as Record<string, unknown>).status)}</p>
                  <p>{String((output.test_readiness_summary as Record<string, unknown>).rationale)}</p>
                </div>
              )}

              {/* Test Suites */}
              {Array.isArray(output.test_suites) && output.test_suites.length > 0 && (
                <div style={{ marginBottom: 16 }}>
                  <h3>Test Suites ({output.test_suites.length})</h3>
                  {(output.test_suites as Record<string, unknown>[]).map((suite, i) => (
                    <div key={i} style={{ marginBottom: 12, padding: 8, border: "1px solid #ddd" }}>
                      <strong>{String(suite.id)}: {String(suite.name)}</strong>
                      <span style={{ marginLeft: 8, fontSize: "0.85em", color: "#666" }}>
                        [{String(suite.type)}] Priority: {String(suite.priority)}
                      </span>
                      <p style={{ margin: "4px 0" }}>{String(suite.description)}</p>
                      {Array.isArray(suite.test_cases) && (
                        <ul style={{ marginTop: 4 }}>
                          {(suite.test_cases as Record<string, unknown>[]).map((tc, j) => (
                            <li key={j}><strong>{String(tc.id)}</strong>: {String(tc.title)}</li>
                          ))}
                        </ul>
                      )}
                    </div>
                  ))}
                </div>
              )}

              {/* Suggested Test Files */}
              {Array.isArray(output.suggested_test_files) && output.suggested_test_files.length > 0 && (
                <div style={{ marginBottom: 16 }}>
                  <h3>Suggested Test Files</h3>
                  <ul>
                    {(output.suggested_test_files as Record<string, unknown>[]).map((f, i) => (
                      <li key={i}><code>{String(f.path)}</code> ({String(f.change_type)}) — {String(f.purpose)}</li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Recommended Commands */}
              {Array.isArray(output.recommended_commands) && output.recommended_commands.length > 0 && (
                <div style={{ marginBottom: 16 }}>
                  <h3>Recommended Commands</h3>
                  <ul>
                    {(output.recommended_commands as Record<string, unknown>[]).map((c, i) => (
                      <li key={i}><code>{String(c.command)}</code> — {String(c.purpose)}</li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Traceability Matrix */}
              {Array.isArray(output.traceability_matrix) && output.traceability_matrix.length > 0 && (
                <div style={{ marginBottom: 16 }}>
                  <h3>Traceability Matrix</h3>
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
                      {(output.traceability_matrix as Record<string, unknown>[]).map((t, i) => (
                        <tr key={i}>
                          <td>{String(t.source)}</td>
                          <td>{String(t.source_ref)}</td>
                          <td>{Array.isArray(t.test_case_ids) ? t.test_case_ids.join(", ") : ""}</td>
                          <td>{String(t.coverage_status)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              {/* Human Review Notes */}
              {Array.isArray(output.human_review_notes) && output.human_review_notes.length > 0 && (
                <div style={{ marginBottom: 16 }}>
                  <h3>Human Review Notes</h3>
                  <ul>{(output.human_review_notes as string[]).map((n, i) => <li key={i}>{n}</li>)}</ul>
                </div>
              )}

              {/* Full Output Collapse */}
              <details style={{ marginTop: 16 }}>
                <summary>Raw Output JSON</summary>
                <pre style={{ background: "var(--sf-bg)", padding: 12, borderRadius: "var(--sf-radius)", fontSize: "0.82rem", overflow: "auto", maxHeight: 400 }}>
                  {JSON.stringify(output, null, 2)}
                </pre>
              </details>
            </div>
          )}
          </div>
        </div>
      )}
    </AppLayout>
  );
}
