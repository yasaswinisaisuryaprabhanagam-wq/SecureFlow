import { useState, type FormEvent } from "react";
import { useNavigate, Link } from "react-router-dom";
import { signup, type SignupData, ApiError } from "../api/client";
import { useAuth } from "../auth/AuthContext";

export default function SignupPage() {
  const [form, setForm] = useState<SignupData>({
    email: "",
    password: "",
    full_name: "",
  });
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const navigate = useNavigate();
  const { login } = useAuth();

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);

    try {
      await signup(form);
      await login({ email: form.email, password: form.password });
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
        <p className="sf-auth-title">Create your account</p>
        <form onSubmit={handleSubmit}>
          <div className="sf-form-group">
            <label htmlFor="full_name" className="sf-label">Full Name</label>
            <input id="full_name" type="text" required value={form.full_name}
              onChange={(e) => setForm({ ...form, full_name: e.target.value })} className="sf-input" placeholder="Jane Doe" />
          </div>
          <div className="sf-form-group">
            <label htmlFor="email" className="sf-label">Email</label>
            <input id="email" type="email" required value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })} className="sf-input" placeholder="you@example.com" />
          </div>
          <div className="sf-form-group">
            <label htmlFor="password" className="sf-label">Password</label>
            <input id="password" type="password" required minLength={8} value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })} className="sf-input" placeholder="••••••••" />
          </div>
          {error && <div className="sf-alert sf-alert-danger" role="alert">{error}</div>}
          <button type="submit" disabled={submitting} className="sf-btn sf-btn-primary sf-btn-lg sf-btn-full">
            {submitting ? "Creating account..." : "Create Account"}
          </button>
        </form>
        <p style={{ marginTop: 20, textAlign: "center", fontSize: "0.875rem", color: "var(--sf-text-secondary)" }}>
          Already have an account? <Link to="/login">Sign in</Link>
        </p>
      </div>
    </div>
  );
}
