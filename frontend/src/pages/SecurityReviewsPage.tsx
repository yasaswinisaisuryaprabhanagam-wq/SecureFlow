import { useState, useEffect } from "react";
import { useParams } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { ApiError } from "../api/client";
import {
  listDesignArtifacts,
  type DesignArtifactListItem,
} from "../api/design";
import AppLayout from "../components/AppLayout";
import {
  generateSecurityReview,
  listSecurityReviews,
  getSecurityReview,
  approveSecurityReview,
  rejectSecurityReview,
  type SecurityReviewListItem,
  type SecurityReviewDetail,
} from "../api/securityReviews";

export default function SecurityReviewsPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const { token, logout } = useAuth();

  const [approvedDesigns, setApprovedDesigns] = useState<DesignArtifactListItem[]>([]);
  const [reviews, setReviews] = useState<SecurityReviewListItem[]>([]);
  const [selectedReview, setSelectedReview] = useState<SecurityReviewDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState("");

  // Form state
  const [title, setTitle] = useState("");
  const [selectedDesignId, setSelectedDesignId] = useState("");

  const loadData = async () => {
    if (!token || !projectId) return;
    try {
      const [designs, revs] = await Promise.all([
        listDesignArtifacts(token, projectId),
        listSecurityReviews(token, projectId),
      ]);
      setApprovedDesigns(designs.filter((d) => d.status === "approved"));
      setReviews(revs);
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
    if (!token || !selectedDesignId || !title.trim()) return;
    setGenerating(true);
    setError("");
    try {
      const review = await generateSecurityReview(token, selectedDesignId, title.trim());
      setSelectedReview(review);
      setTitle("");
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
      const detail = await getSecurityReview(token, reviewId);
      setSelectedReview(detail);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) { logout(); return; }
      setError("Failed to load review");
    }
  };

  const handleApprove = async () => {
    if (!token || !selectedReview) return;
    try {
      const updated = await approveSecurityReview(token, selectedReview.id);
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
      const updated = await rejectSecurityReview(token, selectedReview.id);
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
    <AppLayout breadcrumb="Security Reviews">
      <div className="sf-page-header">
        <h1>Security Design Reviews</h1>
        <p className="sf-page-header-sub">Generate and review security design reviews from approved design artifacts.</p>
      </div>
      {error && <div className="sf-alert sf-alert-danger" role="alert">{error}</div>}

      {/* Generate Form */}
      <div className="sf-card sf-mb-4">
        <div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Generate Security Review</h2></div>
        <div className="sf-card-body">
        <form onSubmit={handleGenerate} style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "flex-end" }}>
          <div className="sf-form-group">
            <label htmlFor="sr-design" className="sf-label">Approved Design Artifact</label>
            <select
              id="sr-design"
              value={selectedDesignId}
              onChange={(e) => setSelectedDesignId(e.target.value)}
              required
              className="sf-select"
            >
              <option value="">-- Select --</option>
              {approvedDesigns.map((d) => (
                <option key={d.id} value={d.id}>{d.title}</option>
              ))}
            </select>
          </div>
          <div className="sf-form-group">
            <label htmlFor="sr-title" className="sf-label">Review Title</label>
            <input
              id="sr-title"
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              required
              minLength={1}
              className="sf-input"
            />
          </div>
          <button type="submit" disabled={generating || !selectedDesignId || !title.trim()} className="sf-btn sf-btn-primary">
            {generating ? "Generating..." : "Generate"}
          </button>
        </form>
        </div>
      </div>

      {/* List */}
      <h2>Security Reviews</h2>
      {reviews.length === 0 ? (
        <div className="sf-empty"><div className="sf-empty-text">No security reviews yet.</div></div>
      ) : (
        <table className="sf-table sf-table-clickable">
          <thead><tr><th>Title</th><th>Gate</th><th>Status</th></tr></thead>
          <tbody>
            {reviews.map((r) => (
              <tr key={r.id} onClick={() => handleViewReview(r.id)}>
                <td>{r.title}</td>
                <td>
                  <span className={`sf-badge ${r.gate_result === "pass" ? "sf-badge-success" : r.gate_result === "fail" ? "sf-badge-danger" : "sf-badge-primary"}`}>
                    {r.gate_result ? r.gate_result.replace(/_/g, " ").toUpperCase() : "\u2014"}
                  </span>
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
          <p><strong>Gate Result:</strong> <span className={`sf-badge ${selectedReview.gate_result === "pass" ? "sf-badge-success" : selectedReview.gate_result === "fail" ? "sf-badge-danger" : "sf-badge-primary"}`}>{selectedReview.gate_result ? selectedReview.gate_result.replace(/_/g, " ").toUpperCase() : "\u2014"}</span></p>
          <p><strong>Overall Risk:</strong> <span className={`sf-badge ${selectedReview.overall_risk === "low" ? "sf-badge-success" : selectedReview.overall_risk === "critical" || selectedReview.overall_risk === "high" ? "sf-badge-danger" : "sf-badge-primary"}`}>{selectedReview.overall_risk ? selectedReview.overall_risk.toUpperCase() : "\u2014"}</span></p>
          <p><small>Provider: {selectedReview.llm_provider} | Model: {selectedReview.llm_model} | Prompt: {selectedReview.prompt_version}</small></p>

          {selectedReview.error_message && (
            <div className="sf-alert sf-alert-danger"><strong>Error:</strong> {selectedReview.error_message}</div>
          )}

          {/* Approve / Reject */}
          {selectedReview.status === "generated" && (
            <div style={{ margin: "12px 0", display: "flex", gap: 8 }}>
              <button
                onClick={handleApprove}
                disabled={selectedReview.gate_result === "fail"}
                title={selectedReview.gate_result === "fail" ? "Cannot approve: gate result is fail" : ""}
                className="sf-btn sf-btn-success"
              >
                Approve
              </button>
              <button onClick={handleReject} className="sf-btn sf-btn-danger">Reject</button>
            </div>
          )}
          {selectedReview.approved_at && <p style={{ color: "green" }}>Approved at: {new Date(selectedReview.approved_at).toLocaleString()}</p>}
          {selectedReview.rejected_at && <p style={{ color: "orange" }}>Rejected at: {new Date(selectedReview.rejected_at).toLocaleString()}</p>}

          {/* Output sections */}
          {output && (
            <div style={{ marginTop: 16 }}>
              {/* Summary */}
              {!!output.summary && (
                <div style={{ marginBottom: 16 }}>
                  <h3>Summary</h3>
                  <p>{String(output.summary)}</p>
                </div>
              )}

              {/* Risk Assessment */}
              {!!output.risk_assessment && (
                <div style={{ marginBottom: 16 }}>
                  <h3>Risk Assessment</h3>
                  <p><strong>Overall Risk:</strong> {String((output.risk_assessment as Record<string, unknown>).overall_risk)}</p>
                  <p>{String((output.risk_assessment as Record<string, unknown>).rationale)}</p>
                </div>
              )}

              {/* Findings */}
              {Array.isArray(output.findings) && output.findings.length > 0 && (
                <div style={{ marginBottom: 16 }}>
                  <h3>Findings ({output.findings.length})</h3>
                  <FindingsSection findings={output.findings as Record<string, unknown>[]} />
                </div>
              )}

              {/* Checklist */}
              {!!output.checklist && (
                <div style={{ marginBottom: 16 }}>
                  <h3>Security Checklist</h3>
                  <ChecklistSection checklist={output.checklist as Record<string, Record<string, unknown>>} />
                </div>
              )}

              {/* Required before development */}
              {Array.isArray(output.required_before_development) && output.required_before_development.length > 0 && (
                <div style={{ marginBottom: 16 }}>
                  <h3>Required Before Development</h3>
                  <ul>
                    {(output.required_before_development as Record<string, unknown>[]).map((item, i) => (
                      <li key={i}><strong>{String(item.title)}</strong>: {String(item.reason)}</li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Security Test Plan */}
              {!!output.security_test_plan && (
                <div style={{ marginBottom: 16 }}>
                  <h3>Security Test Plan</h3>
                  <TestPlanSection plan={output.security_test_plan as Record<string, unknown[]>} />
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

function FindingsSection({ findings }: { findings: Record<string, unknown>[] }) {
  const severityOrder = ["blocker", "high", "medium", "low", "info"];
  const grouped = severityOrder
    .map((sev) => ({
      severity: sev,
      items: findings.filter((f) => f.severity === sev),
    }))
    .filter((g) => g.items.length > 0);

  return (
    <div>
      {grouped.map((group) => (
        <div key={group.severity} style={{ marginBottom: 12 }}>
          <h4 style={{ textTransform: "capitalize" }}>{group.severity} ({group.items.length})</h4>
          {group.items.map((finding, i) => (
            <div key={i} style={{ marginLeft: 16, marginBottom: 8, padding: 8, border: "1px solid #ddd" }}>
              <p><strong>{String(finding.id)}: {String(finding.title)}</strong></p>
              <p><em>Category:</em> {String(finding.category)} | <em>Area:</em> {String(finding.affected_area)}</p>
              <p><em>Evidence:</em> {String(finding.evidence)}</p>
              <p><em>Risk:</em> {String(finding.risk)}</p>
              <p><em>Recommendation:</em> {String(finding.recommendation)}</p>
            </div>
          ))}
        </div>
      ))}
    </div>
  );
}

function ChecklistSection({ checklist }: { checklist: Record<string, Record<string, unknown>> }) {
  return (
    <table className="sf-table">
      <thead>
        <tr>
          <th>Category</th>
          <th>Status</th>
          <th>Notes</th>
        </tr>
      </thead>
      <tbody>
        {Object.entries(checklist).map(([key, value]) => (
          <tr key={key}>
            <td>{key.replace(/_/g, " ")}</td>
            <td>
              <ChecklistStatusBadge status={String(value.status)} />
            </td>
            <td style={{ fontSize: "0.85em" }}>
              {Array.isArray(value.notes) ? value.notes.join("; ") : ""}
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
    not_applicable: "#6c757d",
    needs_human_review: "#f0ad4e",
  };
  return (
    <span style={{ color: colors[status] || "#333", fontWeight: "bold", fontSize: "0.85em" }}>
      {status.replace(/_/g, " ").toUpperCase()}
    </span>
  );
}

function TestPlanSection({ plan }: { plan: Record<string, unknown[]> }) {
  const sections = Object.entries(plan).filter(([, items]) => Array.isArray(items) && items.length > 0);
  if (sections.length === 0) return <p>No test plan items.</p>;
  return (
    <div>
      {sections.map(([category, items]) => (
        <div key={category} style={{ marginBottom: 8 }}>
          <h4 style={{ textTransform: "capitalize" }}>{category.replace(/_/g, " ")}</h4>
          <ul>
            {(items as string[]).map((item, i) => (
              <li key={i}>{String(item)}</li>
            ))}
          </ul>
        </div>
      ))}
    </div>
  );
}
