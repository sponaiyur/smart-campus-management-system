
import { useCallback, useEffect, useState } from "react";
import { useNavigate, Link } from "react-router-dom";

import { useAuth } from "../context/AuthContext";
import {
  getComplaintOptions,
  getMyComplaints,
  getAIComplaintSummary,
} from "../services/complaint";

import ComplaintForm from "../components/ComplaintForm";
import ComplaintCard from "../components/ComplaintCard";

function StudentDashboard() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const [complaints, setComplaints] = useState([]);
  const [options, setOptions] = useState({
    categories: [],
    locations: [],
    priorities: [],
    statuses: [],
  });

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [aiInsights, setAiInsights] = useState(null);
  const [aiLoading, setAiLoading] = useState(false);
  const [aiError, setAiError] = useState("");

  async function loadAIInsights() {
    try {
      setAiLoading(true);
      setAiError("");
      const result = await getAIComplaintSummary();
      setAiInsights(result);
    } catch (err) {
      setAiError(err.message);
    } finally {
      setAiLoading(false);
    }
  }

  const loadDashboard = useCallback(async () => {
    try {
      setError("");

      const [complaintData, optionData] = await Promise.all([
        getMyComplaints(),
        getComplaintOptions(),
      ]);

      setComplaints(complaintData);
      setOptions(optionData);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  function handleLogout() {
    logout();
    navigate("/login", { replace: true });
  }

  const getStatusName = (complaint) => {
    return options.statuses.find(
      (item) => item.status_id === complaint.status_id
    )?.status_name;
  };

  const openCount = complaints.filter(
    (item) => getStatusName(item) === "OPEN"
  ).length;

  const inProgressCount = complaints.filter(
    (item) => getStatusName(item) === "IN_PROGRESS"
  ).length;

  const resolvedCount = complaints.filter(
    (item) => getStatusName(item) === "RESOLVED"
  ).length;

  if (loading) {
    return (
      <main className="student-dashboard">
        <div className="student-loading">
          <div className="student-loader"></div>
          <p>Loading your dashboard...</p>
        </div>
      </main>
    );
  }

  return (
    <main className="student-dashboard">
      <header className="student-topbar">
        <div className="student-brand">
          <div className="student-brand-icon">SC</div>
          <div>
            <h2>Smart Campus</h2>
            <span>STUDENT PORTAL</span>
          </div>
        </div>

        <nav className="student-nav">
          <Link to="/student" className="student-nav-link active">
            Dashboard
          </Link>
          <Link to="/student/navigator" className="student-nav-link">
            Campus Navigator
          </Link>
          <Link to="/student/timetable" className="student-nav-link">
            Timetable
          </Link>
        </nav>

        <button className="student-logout" onClick={handleLogout}>
          Logout
        </button>
      </header>

      <div className="student-content">
        <section className="student-welcome">
          <div>
            <span className="student-eyebrow">STUDENT SERVICES</span>
            <h1>Welcome back, {user?.full_name}!</h1>
            <p>
              Manage your campus complaints and explore your student services
              from one place.
            </p>
          </div>

          <div className="student-welcome-icon">🎓</div>
        </section>

        {error && (
          <div className="student-error" role="alert">
            {error}
          </div>
        )}

        <section className="student-section">
          <div className="student-section-heading">
            <div>
              <span className="student-eyebrow">OVERVIEW</span>
              <h2>Your Complaint Summary</h2>
              <p>Keep track of the status of your submitted complaints.</p>
            </div>
          </div>

          <div className="student-stats">
            <div className="student-stat-card total">
              <div className="student-stat-top">
                <span>Total Complaints</span>
                <span className="student-stat-icon">📋</span>
              </div>
              <strong>{complaints.length}</strong>
              <small>All submitted complaints</small>
            </div>

            <div className="student-stat-card open">
              <div className="student-stat-top">
                <span>Open</span>
                <span className="student-stat-icon">📨</span>
              </div>
              <strong>{openCount}</strong>
              <small>Awaiting attention</small>
            </div>

            <div className="student-stat-card progress">
              <div className="student-stat-top">
                <span>In Progress</span>
                <span className="student-stat-icon">⚙️</span>
              </div>
              <strong>{inProgressCount}</strong>
              <small>Currently being handled</small>
            </div>

            <div className="student-stat-card resolved">
              <div className="student-stat-top">
                <span>Resolved</span>
                <span className="student-stat-icon">✓</span>
              </div>
              <strong>{resolvedCount}</strong>
              <small>Successfully resolved</small>
            </div>
          </div>
          <h2>AI Complaint Insights</h2>
          <p>
            AI-generated overview of your complaint history.
          </p>

          <button
            onClick={loadAIInsights}
            disabled={aiLoading}
          >
            {aiLoading ? "Analysing..." : "Generate AI Insights"}
          </button>

          {aiError && <p role="alert">{aiError}</p>}

          {aiInsights && (
            <div className="ai-insights">
              <h3>Complaint Summary</h3>
              <p>{aiInsights.summary}</p>

              <h3> Severity Score</h3>
              <strong>
                {aiInsights.severity_score}/10
              </strong>
              <p>{aiInsights.severity_label}</p>
              <p>{aiInsights.reasoning}</p>

              <small>
                AI-generated estimate for demonstration only.
                This does not alter official complaint priorities.
              </small>
            </div>
          )}
        </section>

        <section className="student-section student-form-section">
          <div className="student-section-heading">
            <div>
              <span className="student-eyebrow">CAMPUS SUPPORT</span>
              <h2>Submit a Complaint</h2>
              <p>
                Facing an issue on campus? Let us know so we can help.
              </p>
            </div>
            <div className="student-form-icon">✉</div>
          </div>

          <div className="student-form-wrapper">
            <ComplaintForm onCreated={loadDashboard} />
          </div>
        </section>

        <section className="student-section student-complaints-section">
          <div className="student-section-heading">
            <div>
              <span className="student-eyebrow">YOUR ACTIVITY</span>
              <h2>My Complaints</h2>
              <p>View and track all the complaints you have submitted.</p>
            </div>
          </div>

          {complaints.length === 0 ? (
            <div className="student-empty-state">
              <span>📄</span>
              <h3>No complaints yet</h3>
              <p>
                You haven't submitted any complaints. Use the form above to
                report an issue.
              </p>
            </div>
          ) : (
            <div className="complaint-list student-complaint-list">
              {complaints.map((complaint) => (
                <ComplaintCard
                  key={complaint.complaint_id}
                  complaint={complaint}
                  options={options}
                />
              ))}
            </div>
          )}
        </section>

        <footer className="student-footer">
          Smart Campus Management System · Student Portal
        </footer>
      </div>
    </main>
  );
}

export default StudentDashboard;
