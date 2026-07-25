import { Link } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import AppLayout from "../components/AppLayout";

export default function DashboardPage() {
  const { user } = useAuth();

  if (!user) return null;

  return (
    <AppLayout breadcrumb="Dashboard">
      <div className="sf-page-header">
        <h1>Welcome back, {user.full_name.split(" ")[0]}</h1>
        <p className="sf-page-header-sub">Here's your SecureFlow workspace overview.</p>
      </div>

      <div className="sf-stats">
        <div className="sf-stat-card">
          <div className="sf-stat-label">Role</div>
          <div className="sf-stat-value" style={{ fontSize: "1.1rem" }}>{user.role}</div>
        </div>
        <div className="sf-stat-card">
          <div className="sf-stat-label">Email</div>
          <div className="sf-stat-value" style={{ fontSize: "1.1rem" }}>{user.email}</div>
        </div>
        <div className="sf-stat-card">
          <div className="sf-stat-label">Member Since</div>
          <div className="sf-stat-value" style={{ fontSize: "1.1rem" }}>{new Date(user.created_at).toLocaleDateString()}</div>
        </div>
      </div>

      <div className="sf-section">
        <h2 className="sf-section-title">Quick Actions</h2>
        <div className="sf-nav-grid">
          <Link to="/projects" className="sf-nav-card">
            <span className="sf-nav-card-icon">📁</span>
            <div>
              <div className="sf-nav-card-label">My Projects</div>
              <div className="sf-nav-card-sub">View and manage your projects</div>
            </div>
          </Link>
        </div>
      </div>
    </AppLayout>
  );
}
