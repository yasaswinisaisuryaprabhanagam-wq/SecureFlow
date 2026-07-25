import { useState, useEffect } from "react";
import { useParams } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { ApiError } from "../api/client";
import {
  listDevelopmentPlans,
  type DevelopmentPlanListItem,
} from "../api/developmentPlans";
import AppLayout from "../components/AppLayout";
import {
  generateCodeReview,
  listCodeReviews,
  getCodeReview,
  approveCodeReview,
  rejectCodeReview,
  type CodeReviewListItem,
  type CodeReviewDetail,
} from "../api/codeReviews";

export default function CodeReviewsPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const { token, logout } = useAuth();

  const [approvedPlans, setApprovedPlans] = useState<DevelopmentPlanListItem[]>([]);
  const [reviews, setReviews] = useState<CodeReviewListItem[]>([]);
  const [selectedReview, setSelectedReview] = useState<CodeReviewDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState("");

  const [title, setTitle] = useState("");
  const [selectedPlanId, setSelectedPlanId] = useState("");
  const [diffText, setDiffText] = useState("");

  const loadData = async () => {
    if (!token || !projectId) return;
    try {
      const [plans, crs] = await Promise.all([
        listDevelopmentPlans(token, projectId),
        listCodeReviews(token, projectId),
      ]);
      setApprovedPlans(plans.filter((p) => p.status === "approved"));
      setReviews(crs);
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
    if (!token || !selectedPlanId || !title.trim() || !diffText.trim()) return;
    setGenerating(true);
    setError("");
    try {
      const review = await generateCodeReview(token, selectedPlanId, title.trim(), diffText);
      setSelectedReview(review);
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

  const handleViewReview = async (reviewId: string) => {
    if (!token) return;
    try {
      const detail = await getCodeReview(token, reviewId);
      setSelectedReview(detail);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) { logout(); return; }
      setError("Failed to load review");
    }
  };

  const handleApprove = async () => {
    if (!token || !selectedReview) return;
    try {
      const updated = await approveCodeReview(token, selectedReview.id);
      setSelectedReview(updated);
      await loadData();
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) { logout(); return; }
      setError(err instanceof ApiError ? err.message : "Approve failed");
    }
  };

  const handleReject = async () => {
    if (!token || !selectedReview) return;
    try {
      const updated = await rejectCodeReview(token, selectedReview.id);
      setSelectedReview(updated);
      await loadData();
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) { logout(); return; }
      setError(err instanceof ApiError ? err.message : "Reject failed");
    }
  };

  if (loading) return <AppLayout><div className="sf-loading-page"><div className="sf-spinner" />Loading...</div></AppLayout>;

  const output = selectedReview?.output as Record<string, unknown> | null;

  return (
    <AppLayout breadcrumb="Code Reviews">
      <div className="sf-page-header">
        <h1>Code Reviews</h1>
        <p className="sf-page-header-sub">Generate and review code reviews from approved development plans.</p>
      </div>
      {error && <div className="sf-alert sf-alert-danger" role="alert">{error}</div>}

      {/* Generate Form */}
      <div className="sf-card sf-mb-4">
        <div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Generate Code Review</h2></div>
        <div className="sf-card-body">
        <form onSubmit={handleGenerate}>
          <div className="sf-form-group">
            <label htmlFor="cr-plan" className="sf-label">Approved Development Plan</label>
            <select
              id="cr-plan"
              value={selectedPlanId}
              onChange={(e) => setSelectedPlanId(e.target.value)}
              required
              className="sf-select"
            >
              <option value="">-- Select --</option>
              {approvedPlans.map((p) => (
                <option key={p.id} value={p.id}>{p.title} ({p.readiness_result})</option>
              ))}
            </select>
          </div>
          <div className="sf-form-group">
            <label htmlFor="cr-title" className="sf-label">Review Title</label>
            <input
              id="cr-title"
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              required
              minLength={1}
              className="sf-input"
            />
          </div>
          <div className="sf-form-group">
            <label htmlFor="cr-diff" className="sf-label">Unified Diff</label>
            <textarea
              id="cr-diff"
              value={diffText}
              onChange={(e) => setDiffText(e.target.value)}
              required
              rows={12}
              className="sf-textarea sf-textarea-mono"
              placeholder="Paste unified diff here (git diff output)..."
            />
          </div>
          <button type="submit" disabled={generating || !selectedPlanId || !title.trim() || !diffText.trim()} className="sf-btn sf-btn-primary">
            {generating ? "Generating..." : "Generate Code Review"}
          </button>
        </form>
        </div>
      </div>

      {/* List */}
      <h2>Code Reviews</h2>
      {reviews.length === 0 ? (
        <div className="sf-empty"><div className="sf-empty-text">No code reviews yet.</div></div>
      ) : (
        <table className="sf-table sf-table-clickable">
          <thead><tr><th>Title</th><th>Gate</th><th>Severity</th><th>Status</th></tr></thead>
          <tbody>
            {reviews.map((r) => (
              <tr key={r.id} onClick={() => handleViewReview(r.id)}>
                <td>{r.title}</td>
                <td>
                  <span className={`sf-badge ${r.gate_result === "pass" ? "sf-badge-success" : r.gate_result === "blocked" ? "sf-badge-danger" : "sf-badge-primary"}`}>
                    {r.gate_result ? r.gate_result.replace(/_/g, " ").toUpperCase() : "\u2014"}
                  </span>
                </td>
                <td>
                  {r.max_severity && r.max_severity !== "none" && (
                    <span className={`sf-badge ${r.max_severity === "blocker" || r.max_severity === "major" ? "sf-badge-danger" : "sf-badge-primary"}`}>
                      {r.max_severity.replace(/_/g, " ").toUpperCase()}
                    </span>
                  )}
                </td>
                <td>{r.status}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      {/* Detail */}
      {selectedReview && (
        <div className="sf-card sf-mb-4">
          <div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>{selectedReview.title}</h2></div>
          <div className="sf-card-body">
          <p><strong>Status:</strong> {selectedReview.status}</p>
          <p><strong>Gate Result:</strong> <span className={`sf-badge ${selectedReview.gate_result === "pass" ? "sf-badge-success" : selectedReview.gate_result === "blocked" ? "sf-badge-danger" : "sf-badge-primary"}`}>{selectedReview.gate_result ? selectedReview.gate_result.replace(/_/g, " ").toUpperCase() : "\u2014"}</span></p>
          <p><strong>Max Severity:</strong> {selectedReview.max_severity && selectedReview.max_severity !== "none" ? <span className={`sf-badge ${selectedReview.max_severity === "blocker" || selectedReview.max_severity === "major" ? "sf-badge-danger" : "sf-badge-primary"}`}>{selectedReview.max_severity.replace(/_/g, " ").toUpperCase()}</span> : "\u2014"}</p>
          {selectedReview.diff_hash && <p><strong>Diff Hash:</strong> <code style={{ fontSize: "0.8em" }}>{selectedReview.diff_hash}</code></p>}
          <p><small>Provider: {selectedReview.llm_provider} | Model: {selectedReview.llm_model} | Prompt: {selectedReview.prompt_version}</small></p>

          {selectedReview.error_message && (
            <div className="sf-alert sf-alert-danger"><strong>Error:</strong> {selectedReview.error_message}</div>
          )}

          {selectedReview.status === "generated" && (
            <div style={{ margin: "12px 0", display: "flex", gap: 8 }}>
              {selectedReview.gate_result === "pass" && (
                <button onClick={handleApprove} className="sf-btn sf-btn-success">Approve</button>
              )}
              <button onClick={handleReject} className="sf-btn sf-btn-danger">Reject</button>
              {selectedReview.gate_result !== "pass" && (
                <span style={{ fontSize: "0.85em", color: "#666", alignSelf: "center" }}>
                  (Approval requires gate result: pass)
                </span>
              )}
            </div>
          )}
          {selectedReview.approved_at && <p style={{ color: "green" }}>Approved at: {new Date(selectedReview.approved_at).toLocaleString()}</p>}
          {selectedReview.rejected_at && <p style={{ color: "orange" }}>Rejected at: {new Date(selectedReview.rejected_at).toLocaleString()}</p>}

          {/* Diff Summary */}
          {selectedReview.diff_summary && (
            <div style={{ marginTop: 16 }}>
              <h3>Diff Summary</h3>
              <DiffSummaryView summary={selectedReview.diff_summary} />
            </div>
          )}

          {output && (
            <div style={{ marginTop: 16 }}>
              {!!output.summary && <div style={{ marginBottom: 16 }}><h3>Summary</h3><p>{String(output.summary)}</p></div>}

              {!!output.overall_assessment && (
                <div style={{ marginBottom: 16 }}>
                  <h3>Overall Assessment</h3>
                  <p><strong>Risk Level:</strong> {String((output.overall_assessment as Record<string, unknown>).risk_level)}</p>
                  <p>{String((output.overall_assessment as Record<string, unknown>).rationale)}</p>
                </div>
              )}

              {/* Findings grouped by severity */}
              {Array.isArray(output.findings) && output.findings.length > 0 && (
                <FindingsView findings={output.findings as Record<string, unknown>[]} />
              )}

              {/* Acceptance Criteria Alignment */}
              {Array.isArray(output.acceptance_criteria_alignment) && output.acceptance_criteria_alignment.length > 0 && (
                <div style={{ marginBottom: 16 }}>
                  <h3>Acceptance Criteria Alignment</h3>
                  <ul>{(output.acceptance_criteria_alignment as Record<string, unknown>[]).map((a, i) => (
                    <li key={i}><strong>{String(a.criterion)}</strong> — {String(a.status)} ({String(a.evidence)})</li>
                  ))}</ul>
                </div>
              )}

              {/* Development Plan Alignment */}
              {!!output.development_plan_alignment && (
                <div style={{ marginBottom: 16 }}>
                  <h3>Development Plan Alignment</h3>
                  <p><strong>Status:</strong> {String((output.development_plan_alignment as Record<string, unknown>).status)}</p>
                </div>
              )}

              {/* Security Review Alignment */}
              {!!output.security_review_alignment && (
                <div style={{ marginBottom: 16 }}>
                  <h3>Security Review Alignment</h3>
                  <p><strong>Status:</strong> {String((output.security_review_alignment as Record<string, unknown>).status)}</p>
                </div>
              )}

              {/* Test Assessment */}
              {!!output.test_assessment && (
                <div style={{ marginBottom: 16 }}>
                  <h3>Test Assessment</h3>
                  <p><strong>Status:</strong> {String((output.test_assessment as Record<string, unknown>).status)}</p>
                  {Array.isArray((output.test_assessment as Record<string, unknown>).missing_tests) && (
                    <p><em>Missing:</em> {((output.test_assessment as Record<string, unknown>).missing_tests as string[]).join(", ") || "None"}</p>
                  )}
                </div>
              )}

              {/* Review Checklist */}
              {!!output.review_checklist && (
                <div style={{ marginBottom: 16 }}>
                  <h3>Review Checklist</h3>
                  <ReviewChecklistView checklist={output.review_checklist as Record<string, string>} />
                </div>
              )}

              {/* Required Before Merge */}
              {Array.isArray(output.required_before_merge) && output.required_before_merge.length > 0 && (
                <div style={{ marginBottom: 16 }}>
                  <h3>Required Before Merge</h3>
                  <ul>{(output.required_before_merge as Record<string, unknown>[]).map((item, i) => (
                    <li key={i}><strong>{String(item.title)}</strong>: {String(item.reason)}</li>
                  ))}</ul>
                </div>
              )}

              {/* Recommended Followups */}
              {Array.isArray(output.recommended_followups) && output.recommended_followups.length > 0 && (
                <div style={{ marginBottom: 16 }}>
                  <h3>Recommended Followups</h3>
                  <ul>{(output.recommended_followups as Record<string, unknown>[]).map((item, i) => (
                    <li key={i}><strong>{String(item.title)}</strong> ({String(item.priority)}): {String(item.reason)}</li>
                  ))}</ul>
                </div>
              )}
            </div>
          )}
          </div>
        </div>
      )}
    </AppLayout>
  );
}

function SeverityBadge({ severity }: { severity: string | null }) {
  if (!severity || severity === "none") return null;
  const colors: Record<string, string> = {
    blocker: "#dc3545",
    major: "#e85d00",
    minor: "#f0ad4e",
    quick_win: "#17a2b8",
    observation: "#6c757d",
  };
  return (
    <span
      style={{
        display: "inline-block", padding: "2px 8px", borderRadius: 4,
        fontSize: "0.8em", fontWeight: "bold", color: "#fff",
        background: colors[severity] || "#666",
      }}
      aria-label={`Max severity: ${severity}`}
    >
      {severity.replace(/_/g, " ").toUpperCase()}
    </span>
  );
}

function DiffSummaryView({ summary }: { summary: Record<string, unknown> }) {
  return (
    <div style={{ marginLeft: 16, padding: 8, background: "#f8f9fa", borderRadius: 4 }}>
      <p><strong>Files changed:</strong> {String(summary.file_count)}</p>
      {Array.isArray(summary.files_changed) && (
        <ul style={{ margin: 0 }}>{(summary.files_changed as string[]).map((f, i) => <li key={i} style={{ fontFamily: "monospace", fontSize: "0.85em" }}>{f}</li>)}</ul>
      )}
      {summary.added_lines != null && <p><strong>Added lines:</strong> {String(summary.added_lines)}</p>}
      {summary.removed_lines != null && <p><strong>Removed lines:</strong> {String(summary.removed_lines)}</p>}
    </div>
  );
}

function FindingsView({ findings }: { findings: Record<string, unknown>[] }) {
  const severityOrder = ["blocker", "major", "minor", "quick_win", "observation"];
  const grouped: Record<string, Record<string, unknown>[]> = {};
  for (const f of findings) {
    const sev = String(f.severity);
    if (!grouped[sev]) grouped[sev] = [];
    grouped[sev].push(f);
  }

  return (
    <div style={{ marginBottom: 16 }}>
      <h3>Findings ({findings.length})</h3>
      {severityOrder.map((sev) => {
        const items = grouped[sev];
        if (!items || items.length === 0) return null;
        return (
          <div key={sev} style={{ marginBottom: 12 }}>
            <h4 style={{ textTransform: "uppercase", margin: "8px 0 4px" }}>
              <SeverityBadge severity={sev} /> ({items.length})
            </h4>
            <table className="sf-table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Title</th>
                  <th>File</th>
                  <th>Line</th>
                  <th>Category</th>
                </tr>
              </thead>
              <tbody>
                {items.map((f, i) => (
                  <tr key={i}>
                    <td style={{ fontFamily: "monospace" }}>{String(f.id)}</td>
                    <td>{String(f.title)}</td>
                    <td style={{ fontFamily: "monospace", fontSize: "0.85em" }}>{f.file_path ? String(f.file_path) : "—"}</td>
                    <td>{f.line_anchor ? String(f.line_anchor) : "—"}</td>
                    <td>{String(f.category)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        );
      })}
    </div>
  );
}

function ReviewChecklistView({ checklist }: { checklist: Record<string, string> }) {
  const items = Object.entries(checklist);
  return (
    <table className="sf-table">
      <thead>
        <tr>
          <th>Area</th>
          <th>Status</th>
        </tr>
      </thead>
      <tbody>
        {items.map(([area, status]) => (
          <tr key={area}>
            <td style={{ textTransform: "capitalize" }}>{area.replace(/_/g, " ")}</td>
            <td>
              <ChecklistStatusBadge status={status} />
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function ChecklistStatusBadge({ status }: { status: string }) {
  const colors: Record<string, string> = {
    pass: "#28a745",
    gap: "#dc3545",
    not_verifiable: "#6c757d",
    needs_human_review: "#f0ad4e",
  };
  return (
    <span
      style={{
        display: "inline-block", padding: "2px 6px", borderRadius: 3,
        fontSize: "0.8em", fontWeight: "bold", color: "#fff",
        background: colors[status] || "#666",
      }}
      aria-label={`Checklist status: ${status}`}
    >
      {status.replace(/_/g, " ").toUpperCase()}
    </span>
  );
}
