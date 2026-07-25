import { useState, useEffect } from "react";
import { useParams, Link } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { getProject, type Project } from "../api/projects";
import {
  listWorkItems, createWorkItem, deleteWorkItem,
  listAcceptanceCriteria, createAcceptanceCriterion, deleteAcceptanceCriterion,
  listSecurityRequirements, createSecurityRequirement, deleteSecurityRequirement,
  getAuditLog,
  type WorkItem, type AcceptanceCriterion, type SecurityRequirement, type AuditEntry,
} from "../api/workItems";
import { ApiError } from "../api/client";
import AppLayout from "../components/AppLayout";

export default function ProjectDetailPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const { token, logout } = useAuth();
  const [project, setProject] = useState<Project | null>(null);
  const [workItems, setWorkItems] = useState<WorkItem[]>([]);
  const [audit, setAudit] = useState<AuditEntry[]>([]);
  const [selectedItem, setSelectedItem] = useState<WorkItem | null>(null);
  const [criteria, setCriteria] = useState<AcceptanceCriterion[]>([]);
  const [secReqs, setSecReqs] = useState<SecurityRequirement[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  // Work Item Form
  const [wiTitle, setWiTitle] = useState("");
  const [wiType, setWiType] = useState("story");
  const [wiPriority, setWiPriority] = useState("medium");

  // AC Form
  const [acText, setAcText] = useState("");

  // Security Req Form
  const [srCategory, setSrCategory] = useState("authorization");
  const [srText, setSrText] = useState("");

  const load = async () => {
    if (!token || !projectId) return;
    try {
      const [p, items, logs] = await Promise.all([
        getProject(token, projectId),
        listWorkItems(token, projectId),
        getAuditLog(token, projectId),
      ]);
      setProject(p);
      setWorkItems(items);
      setAudit(logs);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) { logout(); return; }
      setError("Failed to load project");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, [token, projectId]);

  const loadDetails = async (item: WorkItem) => {
    if (!token) return;
    setSelectedItem(item);
    try {
      const [ac, sr] = await Promise.all([
        listAcceptanceCriteria(token, item.id),
        listSecurityRequirements(token, item.id),
      ]);
      setCriteria(ac);
      setSecReqs(sr);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) { logout(); return; }
      setError("Failed to load work item details");
    }
  };

  const handleCreateWorkItem = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token || !projectId || !wiTitle.trim()) return;
    try {
      await createWorkItem(token, projectId, { item_type: wiType, title: wiTitle.trim(), priority: wiPriority });
      setWiTitle("");
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to create work item");
    }
  };

  const handleDeleteWorkItem = async (id: string) => {
    if (!token) return;
    await deleteWorkItem(token, id);
    setSelectedItem(null);
    await load();
  };

  const handleAddAC = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token || !selectedItem || !acText.trim()) return;
    await createAcceptanceCriterion(token, selectedItem.id, acText.trim());
    setAcText("");
    await loadDetails(selectedItem);
    await load();
  };

  const handleDeleteAC = async (id: string) => {
    if (!token || !selectedItem) return;
    await deleteAcceptanceCriterion(token, id);
    await loadDetails(selectedItem);
  };

  const handleAddSR = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token || !selectedItem || !srText.trim()) return;
    await createSecurityRequirement(token, selectedItem.id, { category: srCategory, requirement: srText.trim() });
    setSrText("");
    await loadDetails(selectedItem);
    await load();
  };

  const handleDeleteSR = async (id: string) => {
    if (!token || !selectedItem) return;
    await deleteSecurityRequirement(token, id);
    await loadDetails(selectedItem);
  };

  if (loading) return <AppLayout><div className="sf-loading-page"><div className="sf-spinner" />Loading...</div></AppLayout>;
  if (!project) return <AppLayout><div className="sf-empty"><div className="sf-empty-icon">🔍</div><div className="sf-empty-text">Project not found.</div></div></AppLayout>;

  const NAV_ITEMS = [
    { to: `/projects/${projectId}/planning`, icon: "🤖", label: "Planning", sub: "Generate planning drafts" },
    { to: `/projects/${projectId}/design`, icon: "🏗️", label: "Design", sub: "Design handoff artifacts" },
    { to: `/projects/${projectId}/security-reviews`, icon: "🔒", label: "Security Review", sub: "Security design reviews" },
    { to: `/projects/${projectId}/development-plans`, icon: "📋", label: "Dev Plans", sub: "Development plans" },
    { to: `/projects/${projectId}/code-reviews`, icon: "🔍", label: "Code Review", sub: "Code review analysis" },
    { to: `/projects/${projectId}/test-plans`, icon: "🧪", label: "Test Plans", sub: "Test plan generation" },
    { to: `/projects/${projectId}/security-test-plans`, icon: "🛡️", label: "Security Tests", sub: "Security test plans" },
    { to: `/projects/${projectId}/deployment-readiness`, icon: "🚀", label: "Deployment", sub: "Deployment readiness" },
    { to: `/projects/${projectId}/orchestration`, icon: "🔄", label: "Orchestrator", sub: "SDLC lifecycle state" },
    { to: `/projects/${projectId}/agent-execution`, icon: "▶️", label: "Execution", sub: "Human-in-the-loop" },
    { to: `/projects/${projectId}/agent-execution/observability`, icon: "📊", label: "Observability", sub: "Run history & metrics" },
    { to: `/projects/${projectId}/policy`, icon: "🛡️", label: "Policy", sub: "Safety & policy checks" },
    { to: `/projects/${projectId}/release-governance`, icon: "🌟", label: "Release", sub: "Release governance" },
  ];

  return (
    <AppLayout breadcrumb={`Projects / ${project.name}`}>
      <div className="sf-page-header">
        <h1>{project.name}</h1>
        {project.description && <p className="sf-page-header-sub">{project.description}</p>}
        <div className="sf-mt-2">
          <span className={`sf-badge ${project.status === "active" ? "sf-badge-success" : "sf-badge-neutral"}`}>{project.status}</span>
        </div>
      </div>

      {error && <div className="sf-alert sf-alert-danger" role="alert">{error}</div>}

      {/* SDLC Agent Navigation */}
      <div className="sf-section">
        <h2 className="sf-section-title">SDLC Agents & Workflows</h2>
        <div className="sf-nav-grid">
          {NAV_ITEMS.map(n => (
            <Link key={n.to} to={n.to} className="sf-nav-card">
              <span className="sf-nav-card-icon">{n.icon}</span>
              <div>
                <div className="sf-nav-card-label">{n.label}</div>
                <div className="sf-nav-card-sub">{n.sub}</div>
              </div>
            </Link>
          ))}
        </div>
      </div>

      {/* Work Item Form */}
      <div className="sf-card sf-mb-4">
        <div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Add Work Item</h2></div>
        <div className="sf-card-body">
          <form onSubmit={handleCreateWorkItem} style={{ display: "flex", gap: 12, flexWrap: "wrap", alignItems: "flex-end" }}>
            <div className="sf-form-group" style={{ marginBottom: 0 }}>
              <label htmlFor="wi-type" className="sf-label">Type</label>
              <select id="wi-type" value={wiType} onChange={e => setWiType(e.target.value)} className="sf-select">
                <option value="epic">Epic</option><option value="story">Story</option><option value="task">Task</option>
              </select>
            </div>
            <div className="sf-form-group" style={{ flex: 1, minWidth: 200, marginBottom: 0 }}>
              <label htmlFor="wi-title" className="sf-label">Title</label>
              <input id="wi-title" type="text" required value={wiTitle} onChange={e => setWiTitle(e.target.value)} className="sf-input" />
            </div>
            <div className="sf-form-group" style={{ marginBottom: 0 }}>
              <label htmlFor="wi-priority" className="sf-label">Priority</label>
              <select id="wi-priority" value={wiPriority} onChange={e => setWiPriority(e.target.value)} className="sf-select">
                <option value="low">Low</option><option value="medium">Medium</option><option value="high">High</option><option value="critical">Critical</option>
              </select>
            </div>
            <button type="submit" className="sf-btn sf-btn-primary">Add</button>
          </form>
        </div>
      </div>

      {/* Work Items */}
      <div className="sf-card sf-mb-4">
        <div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Work Items ({workItems.length})</h2></div>
        <div className="sf-card-body" style={{ padding: workItems.length ? 0 : undefined }}>
          {workItems.length === 0 ? (
            <div className="sf-empty"><div className="sf-empty-text">No work items yet.</div></div>
          ) : (
            <table className="sf-table sf-table-clickable">
              <thead><tr><th>Type</th><th>Title</th><th>Status</th><th>Priority</th><th></th></tr></thead>
              <tbody>
                {workItems.map(wi => (
                  <tr key={wi.id} onClick={() => loadDetails(wi)} style={selectedItem?.id === wi.id ? { background: "var(--sf-primary-light)" } : {}}>
                    <td><span className="sf-badge sf-badge-neutral">{wi.item_type}</span></td>
                    <td style={{ fontWeight: 600 }}>{wi.title}</td>
                    <td><span className="sf-badge sf-badge-primary">{wi.status}</span></td>
                    <td><span className={`sf-badge ${wi.priority === "critical" ? "sf-badge-danger" : wi.priority === "high" ? "sf-badge-warning" : "sf-badge-neutral"}`}>{wi.priority}</span></td>
                    <td><button onClick={e => { e.stopPropagation(); handleDeleteWorkItem(wi.id); }} className="sf-btn sf-btn-ghost sf-btn-sm">✕</button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>

      {/* Selected Item */}
      {selectedItem && (
        <div className="sf-card sf-mb-4" style={{ borderColor: "var(--sf-primary)" }}>
          <div className="sf-card-header">
            <h3 style={{ fontSize: "1rem" }}>{selectedItem.title}</h3>
            <div className="sf-flex sf-gap-2">
              <span className="sf-badge sf-badge-neutral">{selectedItem.item_type}</span>
              <span className="sf-badge sf-badge-primary">{selectedItem.status}</span>
              <span className={`sf-badge ${selectedItem.priority === "critical" ? "sf-badge-danger" : "sf-badge-neutral"}`}>{selectedItem.priority}</span>
            </div>
          </div>
          <div className="sf-card-body">
            {/* Acceptance Criteria */}
            <div className="sf-section">
              <h4 className="sf-section-title">Acceptance Criteria ({criteria.length})</h4>
              {criteria.map(ac => (
                <div key={ac.id} className="sf-flex sf-items-center sf-justify-between sf-mb-2" style={{ padding: "6px 0", borderBottom: "1px solid var(--sf-border)" }}>
                  <span>{ac.is_completed ? "✅" : "⬜"} {ac.text}</span>
                  <button onClick={() => handleDeleteAC(ac.id)} className="sf-btn sf-btn-ghost sf-btn-sm">✕</button>
                </div>
              ))}
              <form onSubmit={handleAddAC} className="sf-flex sf-gap-2 sf-mt-3">
                <label htmlFor="ac-text" style={{ position: "absolute", width: 1, height: 1, overflow: "hidden" }}>Criterion text</label>
                <input id="ac-text" type="text" placeholder="Add acceptance criterion..." required value={acText} onChange={e => setAcText(e.target.value)} className="sf-input" style={{ flex: 1 }} />
                <button type="submit" className="sf-btn sf-btn-secondary sf-btn-sm">Add</button>
              </form>
            </div>

            {/* Security Requirements */}
            <div className="sf-section sf-mt-4">
              <h4 className="sf-section-title">Security Requirements ({secReqs.length})</h4>
              {secReqs.map(sr => (
                <div key={sr.id} className="sf-flex sf-items-center sf-justify-between sf-mb-2" style={{ padding: "6px 0", borderBottom: "1px solid var(--sf-border)" }}>
                  <span><span className="sf-badge sf-badge-warning">{sr.category}</span> {sr.requirement} <span className="sf-badge sf-badge-neutral">{sr.status}</span></span>
                  <button onClick={() => handleDeleteSR(sr.id)} className="sf-btn sf-btn-ghost sf-btn-sm">✕</button>
                </div>
              ))}
              <form onSubmit={handleAddSR} className="sf-flex sf-gap-2 sf-mt-3" style={{ flexWrap: "wrap" }}>
                <select id="sr-category" value={srCategory} onChange={e => setSrCategory(e.target.value)} className="sf-select" style={{ width: "auto" }}>
                  <option value="authentication">Authentication</option><option value="authorization">Authorization</option>
                  <option value="input_validation">Input Validation</option><option value="data_protection">Data Protection</option>
                  <option value="audit_logging">Audit Logging</option><option value="privacy">Privacy</option>
                  <option value="secrets">Secrets</option><option value="dependency_security">Dependency Security</option>
                  <option value="other">Other</option>
                </select>
                <label htmlFor="sr-text" style={{ position: "absolute", width: 1, height: 1, overflow: "hidden" }}>Requirement</label>
                <input id="sr-text" type="text" required value={srText} onChange={e => setSrText(e.target.value)} className="sf-input" style={{ flex: 1, minWidth: 200 }} placeholder="Security requirement..." />
                <button type="submit" className="sf-btn sf-btn-secondary sf-btn-sm">Add</button>
              </form>
            </div>
          </div>
        </div>
      )}

      {/* Audit Log */}
      <div className="sf-card">
        <div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Audit Log ({audit.length})</h2></div>
        <div className="sf-card-body" style={{ padding: audit.length ? 0 : undefined }}>
          {audit.length === 0 ? (
            <div className="sf-empty"><div className="sf-empty-text">No activity yet.</div></div>
          ) : (
            <table className="sf-table">
              <thead><tr><th>Time</th><th>Action</th><th>Entity</th><th>Details</th></tr></thead>
              <tbody>
                {audit.map(a => (
                  <tr key={a.id}>
                    <td style={{ whiteSpace: "nowrap", fontSize: "0.8rem" }}>{new Date(a.created_at).toLocaleString()}</td>
                    <td><span className="sf-badge sf-badge-primary">{a.action}</span></td>
                    <td><span className="sf-badge sf-badge-neutral">{a.entity_type}</span></td>
                    <td style={{ maxWidth: 300, overflow: "hidden", textOverflow: "ellipsis", fontSize: "0.8rem", color: "var(--sf-text-muted)" }}>{a.metadata_json || "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>
    </AppLayout>
  );
}
