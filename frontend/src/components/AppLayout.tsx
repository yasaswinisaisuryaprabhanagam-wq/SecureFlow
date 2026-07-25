import { Link, useLocation, useParams } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";

const MAIN_NAV = [
  { to: "/dashboard", icon: "📊", label: "Dashboard" },
  { to: "/projects", icon: "📁", label: "Projects" },
];

interface Props {
  children: React.ReactNode;
  breadcrumb?: string;
}

export default function AppLayout({ children, breadcrumb }: Props) {
  const { user, logout } = useAuth();
  const location = useLocation();
  const { projectId } = useParams<{ projectId: string }>();

  const projectNav = projectId ? [
    { to: `/projects/${projectId}`, icon: "📋", label: "Overview" },
    { to: `/projects/${projectId}/planning`, icon: "🤖", label: "Planning" },
    { to: `/projects/${projectId}/design`, icon: "🏗️", label: "Design" },
    { to: `/projects/${projectId}/security-reviews`, icon: "🔒", label: "Security Review" },
    { to: `/projects/${projectId}/development-plans`, icon: "📋", label: "Dev Plans" },
    { to: `/projects/${projectId}/code-reviews`, icon: "🔍", label: "Code Review" },
    { to: `/projects/${projectId}/test-plans`, icon: "🧪", label: "Test Plans" },
    { to: `/projects/${projectId}/security-test-plans`, icon: "🛡️", label: "Security Tests" },
    { to: `/projects/${projectId}/deployment-readiness`, icon: "🚀", label: "Deployment" },
    { to: `/projects/${projectId}/orchestration`, icon: "🔄", label: "Orchestrator" },
    { to: `/projects/${projectId}/agent-execution`, icon: "▶️", label: "Execution" },
    { to: `/projects/${projectId}/agent-execution/observability`, icon: "📊", label: "Observability" },
    { to: `/projects/${projectId}/policy`, icon: "🛡️", label: "Policy" },
    { to: `/projects/${projectId}/release-governance`, icon: "🌟", label: "Release" },
    { to: `/projects/${projectId}/deployment-execution-gov`, icon: "🚀", label: "Deploy Gov" },
    { to: `/projects/${projectId}/operations-dashboard`, icon: "📊", label: "Ops Dashboard" },
    { to: `/projects/${projectId}/hardening`, icon: "🔒", label: "Hardening" },
  ] : [];

  const isActive = (to: string) => location.pathname === to;

  return (
    <div className="sf-app">
      <aside className="sf-sidebar">
        <div className="sf-sidebar-brand">
          <div className="sf-sidebar-brand-icon">SF</div>
          <div className="sf-sidebar-brand-text">SecureFlow</div>
        </div>
        <nav className="sf-sidebar-nav">
          <div className="sf-sidebar-section">
            <div className="sf-sidebar-section-label">Main</div>
            {MAIN_NAV.map(n => (
              <Link key={n.to} to={n.to} className={`sf-sidebar-link ${isActive(n.to) ? "active" : ""}`}>
                <span className="sf-sidebar-link-icon">{n.icon}</span>
                {n.label}
              </Link>
            ))}
          </div>
          {projectNav.length > 0 && (
            <div className="sf-sidebar-section">
              <div className="sf-sidebar-section-label">Project</div>
              {projectNav.map(n => (
                <Link key={n.to} to={n.to} className={`sf-sidebar-link ${isActive(n.to) ? "active" : ""}`}>
                  <span className="sf-sidebar-link-icon">{n.icon}</span>
                  {n.label}
                </Link>
              ))}
            </div>
          )}
        </nav>
        <div className="sf-sidebar-footer">
          <button className="sf-sidebar-link" onClick={logout} style={{ color: "rgba(255,255,255,0.5)" }}>
            <span className="sf-sidebar-link-icon">🚪</span>
            Log Out
          </button>
        </div>
      </aside>
      <div className="sf-main">
        <header className="sf-topbar">
          <div className="sf-topbar-breadcrumb">
            {breadcrumb || location.pathname.split("/").filter(Boolean).map((seg, i) => (
              <span key={i}>{i > 0 && <span style={{ margin: "0 4px" }}>/</span>}{seg.replace(/-/g, " ")}</span>
            ))}
          </div>
          <div className="sf-topbar-actions">
            {user && (
              <div className="sf-topbar-user">
                <div className="sf-topbar-avatar">{user.full_name.charAt(0).toUpperCase()}</div>
                <span>{user.full_name}</span>
              </div>
            )}
          </div>
        </header>
        <main className="sf-content">
          {children}
        </main>
      </div>
    </div>
  );
}
