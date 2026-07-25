import { useState, type FormEvent } from "react";
import { useNavigate, Link } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { ApiError } from "../api/client";

export default function LoginPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const navigate = useNavigate();
  const { login } = useAuth();

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);

    try {
      await login({ email, password });
      navigate("/dashboard");
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError("An unexpected error occurred");
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="sf-auth-page">
      <div className="sf-auth-card">
        <div className="sf-auth-logo">
          <div className="sf-auth-logo-icon">SF</div>
          <div className="sf-auth-logo-text">SecureFlow</div>
        </div>
        <p className="sf-auth-title">Sign in to your account</p>
        <form onSubmit={handleSubmit}>
          <div className="sf-form-group">
            <label htmlFor="email" className="sf-label">Email</label>
            <input
              id="email"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="sf-input"
              placeholder="you@example.com"
            />
          </div>
          <div className="sf-form-group">
            <label htmlFor="password" className="sf-label">Password</label>
            <input
              id="password"
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="sf-input"
              placeholder="••••••••"
            />
          </div>
          {error && <div className="sf-alert sf-alert-danger" role="alert">{error}</div>}
          <button type="submit" disabled={submitting} className="sf-btn sf-btn-primary sf-btn-lg sf-btn-full">
            {submitting ? "Signing in..." : "Sign In"}
          </button>
        </form>
        <p style={{ marginTop: 20, textAlign: "center", fontSize: "0.875rem", color: "var(--sf-text-secondary)" }}>
          Don&apos;t have an account? <Link to="/signup">Create one</Link>
        </p>
      </div>
    </div>
  );
}
