import { useState, useEffect } from "react";
import { useParams } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { ApiError } from "../api/client";
import {
  listSecurityReviews,
  type SecurityReviewListItem,
} from "../api/securityReviews";
import AppLayout from "../components/AppLayout";
import {
  generateDevelopmentPlan,
  listDevelopmentPlans,
  getDevelopmentPlan,
  approveDevelopmentPlan,
  rejectDevelopmentPlan,
  type DevelopmentPlanListItem,
  type DevelopmentPlanDetail,
} from "../api/developmentPlans";

export default function DevelopmentPlansPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const { token, logout } = useAuth();

  const [approvedReviews, setApprovedReviews] = useState<SecurityReviewListItem[]>([]);
  const [plans, setPlans] = useState<DevelopmentPlanListItem[]>([]);
  const [selectedPlan, setSelectedPlan] = useState<DevelopmentPlanDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState("");

  const [title, setTitle] = useState("");
  const [selectedReviewId, setSelectedReviewId] = useState("");

  const loadData = async () => {
    if (!token || !projectId) return;
    try {
      const [reviews, devPlans] = await Promise.all([
        listSecurityReviews(token, projectId),
        listDevelopmentPlans(token, projectId),
      ]);
      setApprovedReviews(
        reviews.filter(
          (r) =>
            r.status === "approved" &&
            (r.gate_result === "pass" || r.gate_result === "conditional_pass")
        )
      );
      setPlans(devPlans);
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
    if (!token || !selectedReviewId || !title.trim()) return;
    setGenerating(true);
    setError("");
    try {
      const plan = await generateDevelopmentPlan(token, selectedReviewId, title.trim());
      setSelectedPlan(plan);
      setTitle("");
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
      const detail = await getDevelopmentPlan(token, planId);
      setSelectedPlan(detail);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) { logout(); return; }
      setError("Failed to load plan");
    }
  };

  const handleApprove = async () => {
    if (!token || !selectedPlan) return;
    try {
      const updated = await approveDevelopmentPlan(token, selectedPlan.id);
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
      const updated = await rejectDevelopmentPlan(token, selectedPlan.id);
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
    <AppLayout breadcrumb="Development Plans">
      <div className="sf-page-header">
        <h1>Development Plans</h1>
        <p className="sf-page-header-sub">Generate and manage development plans from approved security reviews.</p>
      </div>
      {error && <div className="sf-alert sf-alert-danger" role="alert">{error}</div>}

      {/* Generate Form */}
      <div className="sf-card sf-mb-4">
        <div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Generate Development Plan</h2></div>
        <div className="sf-card-body">
        <form onSubmit={handleGenerate} style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "flex-end" }}>
          <div className="sf-form-group">
            <label htmlFor="dp-review" className="sf-label">Approved Security Review</label>
            <select
              id="dp-review"
              value={selectedReviewId}
              onChange={(e) => setSelectedReviewId(e.target.value)}
              required
              className="sf-select"
            >
              <option value="">-- Select --</option>
              {approvedReviews.map((r) => (
                <option key={r.id} value={r.id}>{r.title} ({r.gate_result})</option>
              ))}
            </select>
          </div>
          <div className="sf-form-group">
            <label htmlFor="dp-title" className="sf-label">Plan Title</label>
            <input
              id="dp-title"
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              required
              minLength={1}
              className="sf-input"
            />
          </div>
          <button type="submit" disabled={generating || !selectedReviewId || !title.trim()} className="sf-btn sf-btn-primary">
            {generating ? "Generating..." : "Generate"}
          </button>
        </form>
        </div>
      </div>

      {/* List */}
      <h2>Development Plans</h2>
      {plans.length === 0 ? (
        <div className="sf-empty"><div className="sf-empty-text">No development plans yet.</div></div>
      ) : (
        <table className="sf-table sf-table-clickable">
          <thead><tr><th>Title</th><th>Readiness</th><th>Status</th></tr></thead>
          <tbody>
            {plans.map((p) => (
              <tr key={p.id} onClick={() => handleViewPlan(p.id)}>
                <td>{p.title}</td>
                <td>
                  <span className={`sf-badge ${p.readiness_result === "ready" ? "sf-badge-success" : p.readiness_result === "blocked" ? "sf-badge-danger" : "sf-badge-primary"}`}>
                    {p.readiness_result ? p.readiness_result.replace(/_/g, " ").toUpperCase() : "\u2014"}
                  </span>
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
          <p><strong>Readiness:</strong> <span className={`sf-badge ${selectedPlan.readiness_result === "ready" ? "sf-badge-success" : selectedPlan.readiness_result === "blocked" ? "sf-badge-danger" : "sf-badge-primary"}`}>{selectedPlan.readiness_result ? selectedPlan.readiness_result.replace(/_/g, " ").toUpperCase() : "\u2014"}</span></p>
          <p><strong>Security Gate:</strong> <span className={`sf-badge ${selectedPlan.security_gate_result === "pass" ? "sf-badge-success" : selectedPlan.security_gate_result === "fail" ? "sf-badge-danger" : "sf-badge-primary"}`}>{selectedPlan.security_gate_result ? selectedPlan.security_gate_result.replace(/_/g, " ").toUpperCase() : "\u2014"}</span></p>
          <p><small>Provider: {selectedPlan.llm_provider} | Model: {selectedPlan.llm_model} | Prompt: {selectedPlan.prompt_version}</small></p>

          {selectedPlan.error_message && (
            <div className="sf-alert sf-alert-danger"><strong>Error:</strong> {selectedPlan.error_message}</div>
          )}

          {selectedPlan.status === "generated" && (
            <div style={{ margin: "12px 0", display: "flex", gap: 8 }}>
              <button onClick={handleApprove} className="sf-btn sf-btn-success">Approve</button>
              <button onClick={handleReject} className="sf-btn sf-btn-danger">Reject</button>
            </div>
          )}
          {selectedPlan.approved_at && <p style={{ color: "green" }}>Approved at: {new Date(selectedPlan.approved_at).toLocaleString()}</p>}
          {selectedPlan.rejected_at && <p style={{ color: "orange" }}>Rejected at: {new Date(selectedPlan.rejected_at).toLocaleString()}</p>}

          {output && (
            <div style={{ marginTop: 16 }}>
              {!!output.summary && (
                <div style={{ marginBottom: 16 }}>
                  <h3>Summary</h3>
                  <p>{String(output.summary)}</p>
                </div>
              )}

              {!!output.readiness_summary && (
                <div style={{ marginBottom: 16 }}>
                  <h3>Readiness Summary</h3>
                  <p><strong>Status:</strong> {String((output.readiness_summary as Record<string, unknown>).status)}</p>
                  <p>{String((output.readiness_summary as Record<string, unknown>).rationale)}</p>
                </div>
              )}

              {/* Work Breakdown */}
              {Array.isArray(output.work_breakdown) && output.work_breakdown.length > 0 && (
                <div style={{ marginBottom: 16 }}>
                  <h3>Work Breakdown ({output.work_breakdown.length} items)</h3>
                  <WorkBreakdownList items={output.work_breakdown as Record<string, unknown>[]} />
                </div>
              )}

              {/* File Change Plan */}
              {Array.isArray(output.file_change_plan) && output.file_change_plan.length > 0 && (
                <div style={{ marginBottom: 16 }}>
                  <h3>File Change Plan</h3>
                  <FileChangePlanTable items={output.file_change_plan as Record<string, unknown>[]} />
                </div>
              )}

              {/* Implementation Sequence */}
              {Array.isArray(output.implementation_sequence) && output.implementation_sequence.length > 0 && (
                <div style={{ marginBottom: 16 }}>
                  <h3>Implementation Sequence</h3>
                  <ImplementationSequenceList steps={output.implementation_sequence as Record<string, unknown>[]} />
                </div>
              )}

              {/* Backend Plan */}
              {!!output.backend_plan && (
                <PlanSection title="Backend Plan" plan={output.backend_plan as Record<string, unknown[]>} />
              )}

              {/* Frontend Plan */}
              {!!output.frontend_plan && (
                <PlanSection title="Frontend Plan" plan={output.frontend_plan as Record<string, unknown[]>} />
              )}

              {/* API Plan */}
              {Array.isArray(output.api_plan) && output.api_plan.length > 0 && (
                <div style={{ marginBottom: 16 }}>
                  <h3>API Plan</h3>
                  {(output.api_plan as Record<string, unknown>[]).map((ep, i) => (
                    <div key={i} style={{ marginLeft: 16, marginBottom: 8, padding: 8, border: "1px solid #ddd" }}>
                      <p><strong>{String(ep.method)} {String(ep.path)}</strong> — {String(ep.purpose)}</p>
                      <p><em>Auth:</em> {ep.auth_required ? "Required" : "No"} | <em>Rule:</em> {String(ep.authorization_rule)}</p>
                    </div>
                  ))}
                </div>
              )}

              {/* Database Plan */}
              {!!output.database_plan && (
                <PlanSection title="Database Plan" plan={output.database_plan as Record<string, unknown[]>} />
              )}

              {/* Security Implementation Plan */}
              {!!output.security_implementation_plan && (
                <PlanSection title="Security Implementation Plan" plan={output.security_implementation_plan as Record<string, unknown[]>} />
              )}

              {/* Test Plan */}
              {!!output.test_plan && (
                <PlanSection title="Test Plan" plan={output.test_plan as Record<string, unknown[]>} />
              )}

              {/* Review Checklist */}
              {Array.isArray(output.review_checklist) && output.review_checklist.length > 0 && (
                <div style={{ marginBottom: 16 }}>
                  <h3>Review Checklist</h3>
                  <ul>{(output.review_checklist as string[]).map((item, i) => <li key={i}>{String(item)}</li>)}</ul>
                </div>
              )}

              {/* Definition of Done */}
              {Array.isArray(output.definition_of_done) && output.definition_of_done.length > 0 && (
                <div style={{ marginBottom: 16 }}>
                  <h3>Definition of Done</h3>
                  <ul>{(output.definition_of_done as string[]).map((item, i) => <li key={i}>{String(item)}</li>)}</ul>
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

function WorkBreakdownList({ items }: { items: Record<string, unknown>[] }) {
  return (
    <div>
      {items.map((item, i) => (
        <div key={i} style={{ marginLeft: 16, marginBottom: 8, padding: 8, border: "1px solid #ddd" }}>
          <p><strong>{String(item.id)}: {String(item.title)}</strong></p>
          <p><em>Type:</em> {String(item.type)} | <em>Complexity:</em> {String(item.estimated_complexity)}</p>
          <p>{String(item.description)}</p>
          {Array.isArray(item.depends_on) && item.depends_on.length > 0 && (
            <p><em>Depends on:</em> {(item.depends_on as string[]).join(", ")}</p>
          )}
          {Array.isArray(item.acceptance_criteria) && item.acceptance_criteria.length > 0 && (
            <div><em>Acceptance Criteria:</em><ul>{(item.acceptance_criteria as string[]).map((c, j) => <li key={j}>{String(c)}</li>)}</ul></div>
          )}
        </div>
      ))}
    </div>
  );
}

function FileChangePlanTable({ items }: { items: Record<string, unknown>[] }) {
  return (
    <table className="sf-table">
      <thead>
        <tr>
          <th>Path</th>
          <th>Change Type</th>
          <th>Purpose</th>
          <th>Risk</th>
        </tr>
      </thead>
      <tbody>
        {items.map((item, i) => (
          <tr key={i}>
            <td style={{ fontFamily: "monospace", fontSize: "0.85em" }}>{String(item.path)}</td>
            <td>{String(item.change_type)}</td>
            <td>{String(item.purpose)}</td>
            <td>{String(item.risk_level)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function ImplementationSequenceList({ steps }: { steps: Record<string, unknown>[] }) {
  return (
    <ol>
      {steps.map((step, i) => (
        <li key={i} style={{ marginBottom: 8 }}>
          <strong>{String(step.title)}</strong>
          <p style={{ margin: "4px 0" }}>{String(step.description)}</p>
          {Array.isArray(step.commands_to_run) && step.commands_to_run.length > 0 && (
            <p><em>Commands:</em> {(step.commands_to_run as string[]).map((c, j) => <code key={j} style={{ marginRight: 8 }}>{String(c)}</code>)}</p>
          )}
          {Array.isArray(step.validation) && step.validation.length > 0 && (
            <p><em>Validation:</em> {(step.validation as string[]).join("; ")}</p>
          )}
        </li>
      ))}
    </ol>
  );
}

function PlanSection({ title, plan }: { title: string; plan: Record<string, unknown[]> }) {
  const sections = Object.entries(plan).filter(
    ([, items]) => Array.isArray(items) && items.length > 0
  );
  if (sections.length === 0) return null;
  return (
    <div style={{ marginBottom: 16 }}>
      <h3>{title}</h3>
      {sections.map(([category, items]) => (
        <div key={category} style={{ marginBottom: 8 }}>
          <h4 style={{ textTransform: "capitalize" }}>{category.replace(/_/g, " ")}</h4>
          <ul>{(items as string[]).map((item, i) => <li key={i}>{String(item)}</li>)}</ul>
        </div>
      ))}
    </div>
  );
}
