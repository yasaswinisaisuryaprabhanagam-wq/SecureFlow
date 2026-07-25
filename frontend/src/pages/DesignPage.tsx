import { useState, useEffect } from "react";
import { useParams } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { ApiError } from "../api/client";
import {
  listPlanningDrafts,
  type PlanningDraftListItem,
} from "../api/planning";
import AppLayout from "../components/AppLayout";
import {
  generateDesignArtifact,
  listDesignArtifacts,
  getDesignArtifact,
  approveDesignArtifact,
  rejectDesignArtifact,
  type DesignArtifactListItem,
  type DesignArtifactDetail,
} from "../api/design";

export default function DesignPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const { token, logout } = useAuth();

  const [approvedDrafts, setApprovedDrafts] = useState<PlanningDraftListItem[]>([]);
  const [artifacts, setArtifacts] = useState<DesignArtifactListItem[]>([]);
  const [selectedArtifact, setSelectedArtifact] = useState<DesignArtifactDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState("");

  // Form state
  const [title, setTitle] = useState("");
  const [selectedDraftId, setSelectedDraftId] = useState("");

  const loadData = async () => {
    if (!token || !projectId) return;
    try {
      const [drafts, arts] = await Promise.all([
        listPlanningDrafts(token, projectId),
        listDesignArtifacts(token, projectId),
      ]);
      setApprovedDrafts(drafts.filter((d) => d.status === "approved"));
      setArtifacts(arts);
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
    if (!token || !selectedDraftId || !title.trim()) return;
    setGenerating(true);
    setError("");
    try {
      const artifact = await generateDesignArtifact(token, selectedDraftId, title.trim());
      setSelectedArtifact(artifact);
      setTitle("");
      setSelectedDraftId("");
      await loadData();
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) { logout(); return; }
      setError(err instanceof ApiError ? err.message : "Generation failed");
    } finally {
      setGenerating(false);
    }
  };

  const handleSelectArtifact = async (artifactId: string) => {
    if (!token) return;
    try {
      const detail = await getDesignArtifact(token, artifactId);
      setSelectedArtifact(detail);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) { logout(); return; }
      setError("Failed to load artifact");
    }
  };

  const handleApprove = async () => {
    if (!token || !selectedArtifact) return;
    try {
      const updated = await approveDesignArtifact(token, selectedArtifact.id);
      setSelectedArtifact(updated);
      await loadData();
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) { logout(); return; }
      setError(err instanceof ApiError ? err.message : "Approve failed");
    }
  };

  const handleReject = async () => {
    if (!token || !selectedArtifact) return;
    try {
      const updated = await rejectDesignArtifact(token, selectedArtifact.id);
      setSelectedArtifact(updated);
      await loadData();
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) { logout(); return; }
      setError(err instanceof ApiError ? err.message : "Reject failed");
    }
  };

  if (loading) return <AppLayout><div className="sf-loading-page"><div className="sf-spinner" />Loading...</div></AppLayout>;

  return (
    <AppLayout breadcrumb="Design Agent">
      <div className="sf-page-header">
        <h1>Design Handoff Agent</h1>
        <p className="sf-page-header-sub">Generate and review design artifacts from approved planning drafts.</p>
      </div>
      {error && <div className="sf-alert sf-alert-danger" role="alert">{error}</div>}

      {/* Generate form */}
      <div className="sf-card sf-mb-4">
        <div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Generate Design</h2></div>
        <div className="sf-card-body">
        {approvedDrafts.length === 0 ? (
          <div className="sf-empty"><div className="sf-empty-text">No approved planning drafts available. Approve a planning draft first.</div></div>
        ) : (
          <form onSubmit={handleGenerate} style={{ display: "flex", gap: 8, flexWrap: "wrap", alignItems: "flex-end" }}>
            <div className="sf-form-group">
              <label htmlFor="draft-select" className="sf-label">Approved Planning Draft</label>
              <select
                id="draft-select"
                value={selectedDraftId}
                onChange={(e) => setSelectedDraftId(e.target.value)}
                required
                className="sf-select"
              >
                <option value="">-- Select Draft --</option>
                {approvedDrafts.map((d) => (
                  <option key={d.id} value={d.id}>{d.title}</option>
                ))}
              </select>
            </div>
            <div className="sf-form-group">
              <label htmlFor="design-title" className="sf-label">Design Title</label>
              <input
                id="design-title"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                required
                maxLength={300}
                placeholder="e.g. MVP Technical Design"
                className="sf-input"
              />
            </div>
            <button type="submit" disabled={generating} className="sf-btn sf-btn-primary">
              {generating ? "Generating..." : "Generate Design"}
            </button>
          </form>
        )}
        </div>
      </div>

      {/* Artifact list */}
      <h2>Design Artifacts ({artifacts.length})</h2>
      {artifacts.length === 0 ? (
        <div className="sf-empty"><div className="sf-empty-text">No design artifacts yet.</div></div>
      ) : (
        <table className="sf-table sf-table-clickable">
          <thead><tr><th>Title</th><th>Status</th><th>Created</th></tr></thead>
          <tbody>
            {artifacts.map((a) => (
              <tr key={a.id} onClick={() => handleSelectArtifact(a.id)} style={{ background: selectedArtifact?.id === a.id ? "#e8f4ff" : undefined }}>
                <td><strong>{a.title}</strong></td>
                <td>
                  <span className={`sf-badge ${a.status === "approved" ? "sf-badge-success" : a.status === "rejected" || a.status === "failed" ? "sf-badge-danger" : "sf-badge-primary"}`}>
                    {a.status}
                  </span>
                </td>
                <td>{new Date(a.created_at).toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      {/* Artifact detail */}
      {selectedArtifact && (
        <div className="sf-card sf-mb-4">
          <div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>{selectedArtifact.title}</h2></div>
          <div className="sf-card-body">
          <p>
            Status: <strong>{selectedArtifact.status}</strong>
            {" | "}Provider: {selectedArtifact.llm_provider}
            {" | "}Model: {selectedArtifact.llm_model}
            {" | "}Prompt: {selectedArtifact.prompt_version}
          </p>

          {selectedArtifact.status === "generated" && (
            <div style={{ display: "flex", gap: 8, marginBottom: 16 }}>
              <button onClick={handleApprove} className="sf-btn sf-btn-success">
                ✅ Approve
              </button>
              <button onClick={handleReject} className="sf-btn sf-btn-danger">
                ❌ Reject
              </button>
            </div>
          )}

          {selectedArtifact.error_message && (
            <div className="sf-alert sf-alert-danger">
              <strong>Error:</strong> {selectedArtifact.error_message}
            </div>
          )}

          {selectedArtifact.output && (
            <div>
              {/* Summary */}
              <h3>Summary</h3>
              <p>{(selectedArtifact.output as any).summary}</p>

              {/* Architecture */}
              {(selectedArtifact.output as any).architecture_overview && (
                <>
                  <h3>Architecture Overview</h3>
                  <p><strong>Style:</strong> {(selectedArtifact.output as any).architecture_overview.style}</p>
                  <p>{(selectedArtifact.output as any).architecture_overview.description}</p>
                </>
              )}

              {/* Components */}
              {(selectedArtifact.output as any).components?.length > 0 && (
                <>
                  <h3>Components</h3>
                  <ul>
                    {(selectedArtifact.output as any).components.map((c: any, i: number) => (
                      <li key={i}><strong>{c.name}</strong> ({c.layer}) — {c.responsibility}</li>
                    ))}
                  </ul>
                </>
              )}

              {/* Security Design */}
              {(selectedArtifact.output as any).security_design && (
                <>
                  <h3>Security Design</h3>
                  <ul>
                    {Object.entries((selectedArtifact.output as any).security_design).map(([key, items]: [string, any]) => (
                      items?.length > 0 && (
                        <li key={key}>
                          <strong>{key.replace(/_/g, " ")}:</strong> {items.join(", ")}
                        </li>
                      )
                    ))}
                  </ul>
                </>
              )}

              {/* Threat Model */}
              {(selectedArtifact.output as any).threat_model?.threats?.length > 0 && (
                <>
                  <h3>Threat Model</h3>
                  <ul>
                    {(selectedArtifact.output as any).threat_model.threats.map((t: any, i: number) => (
                      <li key={i}>
                        <strong>[{t.category} / {t.impact}]</strong> {t.threat} — <em>Mitigation: {t.mitigation}</em>
                      </li>
                    ))}
                  </ul>
                </>
              )}

              {/* Implementation Plan */}
              {(selectedArtifact.output as any).implementation_plan?.length > 0 && (
                <>
                  <h3>Implementation Plan</h3>
                  <ol>
                    {(selectedArtifact.output as any).implementation_plan.map((step: any) => (
                      <li key={step.step}>
                        <strong>{step.title}</strong> — {step.description}
                      </li>
                    ))}
                  </ol>
                </>
              )}

              {/* Open Questions */}
              {(selectedArtifact.output as any).open_questions?.length > 0 && (
                <>
                  <h3>Open Questions</h3>
                  <ul>
                    {(selectedArtifact.output as any).open_questions.map((q: string, i: number) => (
                      <li key={i}>{q}</li>
                    ))}
                  </ul>
                </>
              )}

              {/* Raw JSON toggle */}
              <details style={{ marginTop: 16 }}>
                <summary style={{ cursor: "pointer" }}>View Raw JSON</summary>
                <pre style={{ background: "var(--sf-bg)", padding: 12, borderRadius: "var(--sf-radius)", fontSize: "0.82rem", overflow: "auto", maxHeight: 400 }}>
                  {JSON.stringify(selectedArtifact.output, null, 2)}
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
