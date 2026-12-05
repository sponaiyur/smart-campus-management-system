
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { apiRequest } from "../services/api";

function RegisterPage() {
  const navigate = useNavigate();

  const [role, setRole] = useState("STUDENT");
  const [form, setForm] = useState({
    email: "",
    full_name: "",
    password: "",
    confirmPassword: "",
    usn: "",
    admission_year: "",
    employee_no: "",
    designation: "",
  });

  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);

  function updateField(event) {
    setForm({ ...form, [event.target.name]: event.target.value });
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");

    if (form.password !== form.confirmPassword) {
      setError("Passwords do not match");
      return;
    }

    setLoading(true);

    const payload = {
      email: form.email,
      full_name: form.full_name,
      password: form.password,
      ...(role === "STUDENT"
        ? {
            usn: form.usn,
            admission_year: Number(form.admission_year),
          }
        : {
            employee_no: form.employee_no,
            designation: form.designation,
          }),
    };

    try {
      await apiRequest(`/auth/register/${role.toLowerCase()}`, {
        method: "POST",
        body: payload,
      });

      navigate("/login", {
        replace: true,
        state: { registered: true },
      });
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="reg-page">
      <section className="reg-hero">
        <div className="reg-brand">
          <div className="reg-brand-icon">SC</div>
          <span>SMART CAMPUS</span>
        </div>

        <div className="reg-hero-content">
          <span className="reg-eyebrow">JOIN YOUR CAMPUS COMMUNITY</span>

          <h1>Start your smarter campus journey.</h1>

          <p>
            Create your account and experience a connected
            campus platform designed to make academic life
            simpler and more organized.
          </p>

          <div className="reg-feature-list">
            <div>
              <span>✓</span>
              One platform for your campus activities
            </div>
            <div>
              <span>✓</span>
              Easy access to academic resources
            </div>
            <div>
              <span>✓</span>
              Smarter campus navigation and management
            </div>
          </div>
        </div>

        <div className="reg-hero-footer">
          SMART CAMPUS MANAGEMENT SYSTEM
        </div>
      </section>

      <section className="reg-form-section">
        <div className="reg-form-wrapper">
          <div className="reg-mobile-brand">
            <div className="reg-brand-icon">SC</div>
            SMART CAMPUS
          </div>

          <span className="reg-welcome-label">CREATE YOUR ACCOUNT</span>

          <h2>Join Smart Campus</h2>

          <p className="reg-subtitle">
            Fill in your details to get started with your campus portal.
          </p>

          <form className="reg-form" onSubmit={handleSubmit}>
            <div className="reg-field">
              <label htmlFor="reg-role">Account type</label>
              <select
                id="reg-role"
                value={role}
                onChange={(e) => {
                  setRole(e.target.value);
                  setError("");
                }}
              >
                <option value="STUDENT">Student</option>
                <option value="STAFF">Staff</option>
              </select>
            </div>

            <div className="reg-field">
              <label htmlFor="reg-full-name">Full name</label>
              <input
                id="reg-full-name"
                name="full_name"
                type="text"
                placeholder="Enter your full name"
                value={form.full_name}
                onChange={updateField}
                autoComplete="name"
                required
              />
            </div>

            <div className="reg-field">
              <label htmlFor="reg-email">Institutional email</label>
              <input
                id="reg-email"
                name="email"
                type="email"
                placeholder="you@example.com"
                value={form.email}
                onChange={updateField}
                autoComplete="email"
                required
              />
            </div>

            {role === "STUDENT" ? (
              <>
                <div className="reg-field">
                  <label htmlFor="reg-usn">USN</label>
                  <input
                    id="reg-usn"
                    name="usn"
                    type="text"
                    placeholder="Enter your USN"
                    value={form.usn}
                    onChange={updateField}
                    required
                  />
                </div>

                <div className="reg-field">
                  <label htmlFor="reg-admission-year">Admission year</label>
                  <input
                    id="reg-admission-year"
                    name="admission_year"
                    type="number"
                    placeholder="e.g. 2026"
                    value={form.admission_year}
                    onChange={updateField}
                    min="2000"
                    required
                  />
                </div>
              </>
            ) : (
              <>
                <div className="reg-field">
                  <label htmlFor="reg-employee-no">Employee number</label>
                  <input
                    id="reg-employee-no"
                    name="employee_no"
                    type="text"
                    placeholder="Enter your employee number"
                    value={form.employee_no}
                    onChange={updateField}
                    required
                  />
                </div>

                <div className="reg-field">
                  <label htmlFor="reg-designation">Designation</label>
                  <input
                    id="reg-designation"
                    name="designation"
                    type="text"
                    placeholder="Enter your designation"
                    value={form.designation}
                    onChange={updateField}
                    required
                  />
                </div>
              </>
            )}

            <div className="reg-field">
              <label htmlFor="reg-password">Password</label>
              <div className="reg-password-wrapper">
                <input
                  id="reg-password"
                  name="password"
                  type={showPassword ? "text" : "password"}
                  placeholder="Create a password"
                  value={form.password}
                  onChange={updateField}
                  autoComplete="new-password"
                  minLength={8}
                  required
                />
                <button
                  type="button"
                  className="reg-password-toggle"
                  onClick={() => setShowPassword(!showPassword)}
                  aria-label={showPassword ? "Hide password" : "Show password"}
                >
                  {showPassword ? "Hide" : "Show"}
                </button>
              </div>
            </div>

            <div className="reg-field">
              <label htmlFor="reg-confirm-password">Confirm password</label>
              <div className="reg-password-wrapper">
                <input
                  id="reg-confirm-password"
                  name="confirmPassword"
                  type={showConfirmPassword ? "text" : "password"}
                  placeholder="Re-enter your password"
                  value={form.confirmPassword}
                  onChange={updateField}
                  autoComplete="new-password"
                  minLength={8}
                  required
                />
                <button
                  type="button"
                  className="reg-password-toggle"
                  onClick={() =>
                    setShowConfirmPassword(!showConfirmPassword)
                  }
                  aria-label={
                    showConfirmPassword ? "Hide password" : "Show password"
                  }
                >
                  {showConfirmPassword ? "Hide" : "Show"}
                </button>
              </div>
            </div>

            {error && (
              <p className="reg-error" role="alert">
                {error}
              </p>
            )}

            <button
              type="submit"
              className="reg-submit-button"
              disabled={loading}
            >
              {loading ? "Creating account..." : "Create account"}
              {!loading && <span>→</span>}
            </button>
          </form>

          <p className="reg-login-text">
            Already registered? <Link to="/login">Sign in</Link>
          </p>

          <div className="reg-security-note">
            Your campus account is protected by secure authentication.
          </div>
        </div>
      </section>
    </main>
  );
}

export default RegisterPage;
