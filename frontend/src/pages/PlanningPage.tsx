import { useState, useEffect } from "react";
import { useParams } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { ApiError } from "../api/client";
import AppLayout from "../components/AppLayout";
import {
  generatePlanningDraft,
  listPlanningDrafts,
  getPlanningDraft,
  approveDraft,
  rejectDraft,
  type PlanningDraftListItem,
  type PlanningDraftDetail,
  type PlanningOutput,
} from "../api/planning";

export default function PlanningPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const { token, logout } = useAuth();
  const [drafts, setDrafts] = useState<PlanningDraftListItem[]>([]);
  const [selectedDraft, setSelectedDraft] = useState<PlanningDraftDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState("");

  // Form state
  const [title, setTitle] = useState("");
  const [idea, setIdea] = useState("");

  const loadDrafts = async () => {
    if (!token || !projectId) return;
    try {
      const list = await listPlanningDrafts(token, projectId);
      setDrafts(list);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) { logout(); return; }
      setError("Failed to load planning drafts");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { loadDrafts(); }, [token, projectId]);

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token || !projectId || !title.trim() || !idea.trim()) return;
    setGenerating(true);
    setError("");
    try {
      const draft = await generatePlanningDraft(token, projectId, {
        title: title.trim(),
        idea: idea.trim(),
      });
      setSelectedDraft(draft);
      setTitle("");
      setIdea("");
      await loadDrafts();
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) { logout(); return; }
      setError(err instanceof ApiError ? err.message : "Generation failed");
    } finally {
      setGenerating(false);
    }
  };

  const handleSelectDraft = async (draftId: string) => {
    if (!token) return;
    try {
      const detail = await getPlanningDraft(token, draftId);
      setSelectedDraft(detail);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) { logout(); return; }
      setError("Failed to load draft");
    }
  };

  const handleApprove = async () => {
    if (!token || !selectedDraft) return;
    try {
      const updated = await approveDraft(token, selectedDraft.id);
      setSelectedDraft(updated);
      await loadDrafts();
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) { logout(); return; }
      setError(err instanceof ApiError ? err.message : "Approval failed");
    }
  };

  const handleReject = async () => {
    if (!token || !selectedDraft) return;
    try {
      const updated = await rejectDraft(token, selectedDraft.id);
      setSelectedDraft(updated);
      await loadDrafts();
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) { logout(); return; }
      setError(err instanceof ApiError ? err.message : "Rejection failed");
    }
  };

  if (loading) return <AppLayout><div className="sf-loading-page"><div className="sf-spinner" />Loading...</div></AppLayout>;

  return (
    <AppLayout breadcrumb="Planning Agent">
      <div className="sf-page-header">
        <h1>Planning Agent</h1>
        <p className="sf-page-header-sub">Generate and manage planning drafts for your project.</p>
      </div>
      {error && <div className="sf-alert sf-alert-danger" role="alert">{error}</div>}

      {/* Generate Form */}
      <div className="sf-card sf-mb-4">
        <div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Generate Planning Draft</h2></div>
        <div className="sf-card-body">
          <form onSubmit={handleGenerate}>
            <div className="sf-form-group">
              <label htmlFor="plan-title" className="sf-label">Plan Title</label>
              <input id="plan-title" type="text" required value={title} onChange={e => setTitle(e.target.value)} className="sf-input" placeholder="e.g. Auth Module Plan" />
            </div>
            <div className="sf-form-group">
              <label htmlFor="plan-idea" className="sf-label">Feature Idea / Request</label>
              <textarea id="plan-idea" required value={idea} onChange={e => setIdea(e.target.value)} rows={5} className="sf-textarea" placeholder="Describe the feature or product idea you want the Planning Agent to plan..." />
            </div>
            <button type="submit" disabled={generating} className="sf-btn sf-btn-primary">
              {generating ? "Generating..." : "Generate Plan"}
            </button>
          </form>
        </div>
      </div>

      {/* Drafts List */}
      <div className="sf-card sf-mb-4">
        <div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Planning Drafts ({drafts.length})</h2></div>
        <div className="sf-card-body" style={{ padding: drafts.length ? 0 : undefined }}>
          {drafts.length === 0 ? (
            <div className="sf-empty"><div className="sf-empty-icon">📝</div><div className="sf-empty-text">No planning drafts yet. Generate one above.</div></div>
          ) : (
            <table className="sf-table sf-table-clickable">
              <thead><tr><th>Title</th><th>Status</th><th>Created</th></tr></thead>
              <tbody>
                {drafts.map(d => (
                  <tr key={d.id} onClick={() => handleSelectDraft(d.id)} style={selectedDraft?.id === d.id ? { background: "var(--sf-primary-light)" } : {}}>
                    <td style={{ fontWeight: 600 }}>{d.title}</td>
                    <td><span className={`sf-badge ${d.status === "approved" ? "sf-badge-success" : d.status === "rejected" ? "sf-badge-danger" : d.status === "failed" ? "sf-badge-danger" : "sf-badge-primary"}`}>{d.status}</span></td>
                    <td style={{ fontSize: "0.8rem", color: "var(--sf-text-muted)" }}>{new Date(d.created_at).toLocaleDateString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>

      {/* Selected Draft Detail */}
      {selectedDraft && (
        <div className="sf-card sf-mb-4" style={{ borderColor: "var(--sf-primary)" }}>
          <div className="sf-card-header">
            <h2 style={{ fontSize: "1rem" }}>{selectedDraft.title}</h2>
            <div className="sf-flex sf-gap-2 sf-items-center">
              <span className={`sf-badge ${selectedDraft.status === "approved" ? "sf-badge-success" : selectedDraft.status === "rejected" ? "sf-badge-danger" : "sf-badge-primary"}`}>{selectedDraft.status}</span>
              <span style={{ fontSize: "0.78rem", color: "var(--sf-text-muted)" }}>{selectedDraft.llm_provider} / {selectedDraft.llm_model}</span>
            </div>
          </div>
          <div className="sf-card-body">
            {selectedDraft.status === "generated" && (
              <div className="sf-flex sf-gap-2 sf-mb-4">
                <button onClick={handleApprove} className="sf-btn sf-btn-success">Approve</button>
                <button onClick={handleReject} className="sf-btn sf-btn-danger">Reject</button>
              </div>
            )}

            {selectedDraft.error_message && (
              <div className="sf-alert sf-alert-danger">Error: {selectedDraft.error_message}</div>
            )}

            {selectedDraft.output && <PlanningOutputView output={selectedDraft.output} />}
          </div>
        </div>
      )}
    </AppLayout>
  );
}

function PlanningOutputView({ output }: { output: PlanningOutput }) {
  return (
    <div>
      <h3 className="sf-section-title">Summary</h3>
      <p style={{ marginBottom: 16 }}>{output.summary}</p>

      <h3 className="sf-section-title">Goals</h3>
      <ul style={{ paddingLeft: 20, marginBottom: 16 }}>{output.goals.map((g, i) => <li key={i} style={{ marginBottom: 4 }}>{g}</li>)}</ul>

      {output.non_goals.length > 0 && (
        <><h3 className="sf-section-title">Non-Goals</h3>
        <ul style={{ paddingLeft: 20, marginBottom: 16 }}>{output.non_goals.map((g, i) => <li key={i} style={{ marginBottom: 4 }}>{g}</li>)}</ul></>
      )}

      <h3 className="sf-section-title">Personas</h3>
      <div style={{ marginBottom: 16 }}>
        {output.personas.map((p, i) => (
          <div key={i} className="sf-card sf-mb-2" style={{ padding: 12 }}>
            <strong>{p.name}</strong>: {p.description}
            {p.primary_needs.length > 0 && (
              <ul style={{ paddingLeft: 20, marginTop: 4 }}>{p.primary_needs.map((n, j) => <li key={j}>{n}</li>)}</ul>
            )}
          </div>
        ))}
      </div>

      {output.risks.length > 0 && (
        <>
          <h3 className="sf-section-title">Risks</h3>
          <table className="sf-table sf-mb-4">
            <thead><tr><th>Risk</th><th>Impact</th><th>Mitigation</th></tr></thead>
            <tbody>
              {output.risks.map((r, i) => (
                <tr key={i}>
                  <td>{r.risk}</td>
                  <td><span className={`sf-badge ${r.impact === "high" ? "sf-badge-danger" : r.impact === "medium" ? "sf-badge-warning" : "sf-badge-neutral"}`}>{r.impact}</span></td>
                  <td>{r.mitigation}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}

      <h3 className="sf-section-title">Security Considerations</h3>
      <div className="sf-card sf-mb-4" style={{ padding: 16 }}>
        {output.security_considerations.sensitive_data.length > 0 && (
          <div className="sf-mb-2"><strong>Sensitive Data:</strong><ul style={{ paddingLeft: 20 }}>{output.security_considerations.sensitive_data.map((s, i) => <li key={i}>{s}</li>)}</ul></div>
        )}
        {output.security_considerations.roles.length > 0 && (
          <div className="sf-mb-2"><strong>Roles:</strong><ul style={{ paddingLeft: 20 }}>{output.security_considerations.roles.map((s, i) => <li key={i}>{s}</li>)}</ul></div>
        )}
        {output.security_considerations.abuse_cases.length > 0 && (
          <div><strong>Abuse Cases:</strong><ul style={{ paddingLeft: 20 }}>{output.security_considerations.abuse_cases.map((s, i) => <li key={i}>{s}</li>)}</ul></div>
        )}
      </div>

      <h3 className="sf-section-title">Epics</h3>
      {output.epics.map((epic, ei) => (
        <div key={ei} className="sf-card sf-mb-4">
          <div className="sf-card-header"><h4 style={{ fontSize: "0.95rem" }}>{epic.title}</h4></div>
          <div className="sf-card-body">
            <p style={{ marginBottom: 12 }}>{epic.description}</p>
            {epic.stories.map((story, si) => (
              <div key={si} style={{ marginBottom: 12, paddingLeft: 12, borderLeft: "3px solid var(--sf-primary)" }}>
                <strong>{story.title}</strong>
                <p style={{ fontStyle: "italic", margin: "4px 0", fontSize: "0.9rem", color: "var(--sf-text-secondary)" }}>{story.user_story}</p>
                {story.acceptance_criteria.length > 0 && (
                  <div className="sf-mb-2"><span className="sf-label">Acceptance Criteria</span><ul style={{ paddingLeft: 20, fontSize: "0.875rem" }}>{story.acceptance_criteria.map((ac, ai) => <li key={ai}>{ac}</li>)}</ul></div>
                )}
                {story.security_requirements.length > 0 && (
                  <div><span className="sf-label">Security Requirements</span><ul style={{ paddingLeft: 20, fontSize: "0.875rem" }}>{story.security_requirements.map((sr, ri) => <li key={ri}><span className="sf-badge sf-badge-warning">{sr.category}</span> {sr.requirement}</li>)}</ul></div>
                )}
              </div>
            ))}
          </div>
        </div>
      ))}

      {output.open_questions.length > 0 && (
        <><h3 className="sf-section-title">Open Questions</h3>
        <div className="sf-alert sf-alert-info sf-mb-4"><ul style={{ paddingLeft: 20, margin: 0 }}>{output.open_questions.map((q, i) => <li key={i}>{q}</li>)}</ul></div></>
      )}

      <h3 className="sf-section-title">Design Handoff</h3>
      <div className="sf-card" style={{ padding: 16 }}>
        <p style={{ marginBottom: 8 }}>{output.design_handoff.context}</p>
        {output.design_handoff.important_decisions_needed.length > 0 && (
          <div><strong>Decisions Needed:</strong><ul style={{ paddingLeft: 20 }}>{output.design_handoff.important_decisions_needed.map((d, i) => <li key={i}>{d}</li>)}</ul></div>
        )}
      </div>
    </div>
  );
}
