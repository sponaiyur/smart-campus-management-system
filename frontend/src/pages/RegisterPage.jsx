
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
    <main className="page-container">
      <h1>Create Account</h1>

      <form className="login-form" onSubmit={handleSubmit}>
        <label>Account type</label>
        <select value={role} onChange={(e) => setRole(e.target.value)}>
          <option value="STUDENT">Student</option>
          <option value="STAFF">Staff</option>
        </select>

        <label>Full name</label>
        <input name="full_name" value={form.full_name}
          onChange={updateField} required />

        <label>Institutional email</label>
        <input name="email" type="email" value={form.email}
          onChange={updateField} required />

        {role === "STUDENT" ? (
          <>
            <label>USN</label>
            <input name="usn" value={form.usn}
              onChange={updateField} required />

            <label>Admission year</label>
            <input name="admission_year" type="number"
              value={form.admission_year} onChange={updateField}
              min="2000" required />
          </>
        ) : (
          <>
            <label>Employee number</label>
            <input name="employee_no" value={form.employee_no}
              onChange={updateField} required />

            <label>Designation</label>
            <input name="designation" value={form.designation}
              onChange={updateField} required />
          </>
        )}

        <label>Password</label>
        <input name="password" type="password" value={form.password}
          onChange={updateField} minLength={8} required />

        <label>Confirm password</label>
        <input name="confirmPassword" type="password"
          value={form.confirmPassword} onChange={updateField}
          minLength={8} required />

        {error && <p className="error-message">{error}</p>}

        <button type="submit" disabled={loading}>
          {loading ? "Creating account..." : "Register"}
        </button>

        <p>Already registered? <Link to="/login">Login</Link></p>
      </form>
    </main>
  );
}

export default RegisterPage;
