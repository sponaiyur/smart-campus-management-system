
import { useCallback, useEffect, useState } from "react";
import { useNavigate, Link } from "react-router-dom";

import { useAuth } from "../context/AuthContext";
import {
  getComplaintOptions,
  getMyComplaints,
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
    return <main className="page-container">Loading dashboard...</main>;
  }

  return (
    <main className="page-container">
      <header className="dashboard-header">
        <div>
          <h1>Student Dashboard</h1>
          <p>Welcome, {user?.full_name}</p>
        </div>

        <div className="dashboard-actions">
          <Link to="/student/navigator" className="secondary-button">
            Open Student Navigator
          </Link>
          <Link to="/student/timetable" className="secondary-button">
            Open Timetable Navigator
          </Link>

          <button onClick={handleLogout}>Logout</button>
        </div>
      </header>

      {error && <p role="alert">{error}</p>}

      <section className="dashboard-stats">
        <div className="stat-card">
          <h3>Total Complaints</h3>
          <p>{complaints.length}</p>
        </div>

        <div className="stat-card">
          <h3>Open</h3>
          <p>{openCount}</p>
        </div>

        <div className="stat-card">
          <h3>In Progress</h3>
          <p>{inProgressCount}</p>
        </div>

        <div className="stat-card">
          <h3>Resolved</h3>
          <p>{resolvedCount}</p>
        </div>
      </section>

      <ComplaintForm onCreated={loadDashboard} />

      <section className="complaints-section">
        <h2>My Complaints</h2>

        {complaints.length === 0 ? (
          <p>You haven't submitted any complaints yet.</p>
        ) : (
          <div className="complaint-list">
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
    </main>
  );
}

export default StudentDashboard;
