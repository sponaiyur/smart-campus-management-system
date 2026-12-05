
import { useState } from "react";
import { useAuth } from "../context/AuthContext";
import { useNavigate, useLocation, Link } from "react-router-dom";

function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [showPassword, setShowPassword] = useState(false);

  function getDashboardPath(roles) {
    if (roles.includes("ADMIN")) return "/admin";
    if (roles.includes("STAFF")) return "/staff";
    if (roles.includes("STUDENT")) return "/student";

    return "/unauthorized";
  }

  async function handleSubmit(event) {
    event.preventDefault();

    setError("");
    setLoading(true);

    try {
      const user = await login(email, password);
      const destination = location.state?.from?.pathname;

      navigate(destination || getDashboardPath(user.roles), {
        replace: true,
      });
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="auth-page">
      <section className="auth-hero">
        <div className="auth-brand">
          <div className="auth-brand-icon">SC</div>
          <span>SMART CAMPUS</span>
        </div>

        <div className="auth-hero-content">
          <span className="auth-eyebrow">
            YOUR CAMPUS, CONNECTED
          </span>

          <h1>
            Everything your campus needs, in one place.
          </h1>

          <p>
            A smarter way to navigate campus life.
            Access your academic resources, manage
            campus activities and stay connected.
          </p>

          <div className="auth-feature-list">
            <div>
              <span className="auth-feature-icon">✓</span>
              Seamless campus experience
            </div>

            <div>
              <span className="auth-feature-icon">✓</span>
              Smart navigation and timetables
            </div>

            <div>
              <span className="auth-feature-icon">✓</span>
              Centralized campus management
            </div>
          </div>
        </div>

        <div className="auth-hero-footer">
          SMART CAMPUS MANAGEMENT SYSTEM
        </div>
      </section>

      <section className="auth-form-section">
        <div className="auth-form-wrapper">
          <div className="auth-mobile-brand">
            <div className="auth-brand-icon">SC</div>
            SMART CAMPUS
          </div>

          <span className="auth-welcome-label">
            WELCOME BACK
          </span>

          <h2>Sign in to your account</h2>

          <p className="auth-subtitle">
            Enter your credentials to access your campus portal.
          </p>

          <form onSubmit={handleSubmit} className="auth-form">
            <div className="auth-field">
              <label htmlFor="email">Email address</label>

              <input
                id="email"
                type="email"
                placeholder="you@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                autoComplete="username"
                required
              />
            </div>

            <div className="auth-field">
              <label htmlFor="password">Password</label>

              <div className="auth-password-wrapper">
                <input
                  id="password"
                  type={showPassword ? "text" : "password"}
                  placeholder="Enter your password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  autoComplete="current-password"
                  required
                />

                <button
                  type="button"
                  className="auth-password-toggle"
                  onClick={() => setShowPassword(!showPassword)}
                  aria-label={
                    showPassword ? "Hide password" : "Show password"
                  }
                >
                  {showPassword ? "Hide" : "Show"}
                </button>
              </div>
            </div>

            {error && (
              <p className="auth-error" role="alert">
                {error}
              </p>
            )}

            <button
              type="submit"
              className="auth-submit-button"
              disabled={loading}
            >
              {loading ? "Signing you in..." : "Sign in"}
              {!loading && <span>→</span>}
            </button>
          </form>

          <p className="auth-register-text">
            Don't have an account?{" "}
            <Link to="/register">Create an account</Link>
          </p>

          <div className="auth-security-note">
            Your campus account is protected by secure authentication.
          </div>
        </div>
      </section>
    </main>
  );
}

export default LoginPage;
