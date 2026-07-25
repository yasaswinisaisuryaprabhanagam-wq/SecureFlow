import { useState, useEffect } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { listProjects, createProject, deleteProject, type Project } from "../api/projects";
import { ApiError } from "../api/client";
import AppLayout from "../components/AppLayout";

export default function ProjectsPage() {
  const { token, logout } = useAuth();
  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [creating, setCreating] = useState(false);

  const load = async () => {
    if (!token) return;
    try {
      setProjects(await listProjects(token));
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) { logout(); return; }
      setError("Failed to load projects");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, [token]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token || !name.trim()) return;
    setCreating(true);
    setError("");
    try {
      await createProject(token, { name: name.trim(), description: description.trim() || undefined });
      setName("");
      setDescription("");
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to create project");
    } finally {
      setCreating(false);
    }
  };

  const handleDelete = async (id: string) => {
    if (!token) return;
    try {
      await deleteProject(token, id);
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to delete project");
    }
  };

  if (loading) return <AppLayout><div className="sf-loading-page"><div className="sf-spinner" />Loading projects...</div></AppLayout>;

  return (
    <AppLayout breadcrumb="Projects">
      <div className="sf-page-header">
        <h1>Projects</h1>
        <p className="sf-page-header-sub">Manage your secure software delivery projects.</p>
      </div>

      {error && <div className="sf-alert sf-alert-danger" role="alert">{error}</div>}

      <div className="sf-card sf-mb-4">
        <div className="sf-card-header"><h2 style={{ fontSize: "1rem" }}>Create New Project</h2></div>
        <div className="sf-card-body">
          <form onSubmit={handleCreate}>
            <div className="sf-form-group">
              <label htmlFor="project-name" className="sf-label">Project Name</label>
              <input id="project-name" type="text" required value={name}
                onChange={e => setName(e.target.value)} className="sf-input" placeholder="My Secure App" />
            </div>
            <div className="sf-form-group">
              <label htmlFor="project-desc" className="sf-label">Description (optional)</label>
              <textarea id="project-desc" value={description}
                onChange={e => setDescription(e.target.value)} rows={2} className="sf-textarea" placeholder="Brief project description..." />
            </div>
            <button type="submit" disabled={creating} className="sf-btn sf-btn-primary">
              {creating ? "Creating..." : "Create Project"}
            </button>
          </form>
        </div>
      </div>

      <div className="sf-section">
        <h2 className="sf-section-title">Your Projects ({projects.length})</h2>
        {projects.length === 0 ? (
          <div className="sf-empty">
            <div className="sf-empty-icon">📁</div>
            <div className="sf-empty-text">No projects yet. Create your first project above.</div>
          </div>
        ) : (
          <div style={{ display: "grid", gap: 12 }}>
            {projects.map(p => (
              <div key={p.id} className="sf-card" style={{ overflow: "hidden" }}>
                <div className="sf-card-body" style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <div>
                    <Link to={`/projects/${p.id}`} style={{ fontWeight: 700, fontSize: "1rem" }}>{p.name}</Link>
                    {p.description && <p style={{ margin: "4px 0 0", color: "var(--sf-text-secondary)", fontSize: "0.875rem" }}>{p.description}</p>}
                    <div className="sf-mt-2" style={{ display: "flex", gap: 8, alignItems: "center" }}>
                      <span className={`sf-badge ${p.status === "active" ? "sf-badge-success" : "sf-badge-neutral"}`}>{p.status}</span>
                      <span style={{ fontSize: "0.78rem", color: "var(--sf-text-muted)" }}>Created {new Date(p.created_at).toLocaleDateString()}</span>
                    </div>
                  </div>
                  <button onClick={() => handleDelete(p.id)} className="sf-btn sf-btn-ghost sf-btn-sm" title="Delete project">✕</button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </AppLayout>
  );
}
