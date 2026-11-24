import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { useAuth } from "../context/AuthContext";
import {
  getComplaintOptions,
  getComplaintQueue,
  getStaffOptions,
} from "../services/complaint";

function StaffDashboard() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const [complaints, setComplaints] = useState([]);
  const [options, setOptions] = useState(null);
  const [staffMembers, setStaffMembers] = useState([]);

  const [filters, setFilters] = useState({
    status_id: "",
    priority_id: "",
    category_id: "",
    assigned_staff_id: "",
  });

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const isAdmin = user?.roles?.includes("ADMIN");

  const loadQueue = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const data = await getComplaintQueue(filters);
      setComplaints(data);
    } catch (err) {
      setError(err.message || "Unable to load complaint queue.");
    } finally {
      setLoading(false);
    }
  }, [filters]);

  useEffect(() => {
    async function loadInitialData() {
      try {
        const [lookupData, staffData] = await Promise.all([
          getComplaintOptions(),
          getStaffOptions(),
        ]);

        setOptions(lookupData);
        setStaffMembers(staffData);
      } catch (err) {
        setError(err.message || "Unable to load dashboard data.");
        setLoading(false);
      }
    }

    loadInitialData();
  }, []);

  useEffect(() => {
    loadQueue();
  }, [loadQueue]);

  const lookup = useMemo(() => {
    if (!options) return {};

    return {
      categories: Object.fromEntries(
        (options.categories || []).map((item) => [
          item.category_id,
          item.category_name,
        ])
      ),
      priorities: Object.fromEntries(
        (options.priorities || []).map((item) => [
          item.priority_id,
          item.priority_name,
        ])
      ),
      statuses: Object.fromEntries(
        (options.statuses || []).map((item) => [
          item.status_id,
          item.status_name,
        ])
      ),
      locations: Object.fromEntries(
        (options.locations || []).map((item) => [
          item.location_id,
          item.location_name,
        ])
      ),
    };
  }, [options]);

  function updateFilter(event) {
    const { name, value } = event.target;

    setFilters((previous) => ({
      ...previous,
      [name]: value,
    }));
  }

  function clearFilters() {
    setFilters({
      status_id: "",
      priority_id: "",
      category_id: "",
      assigned_staff_id: "",
    });
  }

  function handleLogout() {
    logout();
    navigate("/login", { replace: true });
  }

  const summary = useMemo(() => {
    const counts = {
      total: complaints.length,
      open: 0,
      inProgress: 0,
      resolved: 0,
    };

    complaints.forEach((complaint) => {
      const statusName = lookup.statuses?.[complaint.status_id];

      if (statusName === "OPEN") counts.open += 1;
      if (statusName === "IN_PROGRESS") counts.inProgress += 1;
      if (statusName === "RESOLVED") counts.resolved += 1;
    });

    return counts;
  }, [complaints, lookup]);

  return (
    <main className="page-container dashboard-page">
      <header className="dashboard-header">
        <div>
          <p className="eyebrow">
            {isAdmin ? "ADMINISTRATION" : "STAFF PORTAL"}
          </p>
          <h1>Complaint Management</h1>
          <p className="muted">
            Welcome, {user?.full_name || user?.email}
          </p>
        </div>

        <button className="secondary-button" onClick={handleLogout}>
          Logout
        </button>
      </header>

      <section className="summary-grid">
        <SummaryCard label="Total in queue" value={summary.total} />
        <SummaryCard label="Open" value={summary.open} />
        <SummaryCard label="In progress" value={summary.inProgress} />
        <SummaryCard label="Resolved" value={summary.resolved} />
      </section>

      <section className="panel">
        <div className="section-heading">
          <div>
            <h2>Complaint queue</h2>
            <p className="muted">
              Filter complaints and open a record to manage it.
            </p>
          </div>

          <button className="secondary-button" onClick={loadQueue}>
            Refresh
          </button>
        </div>

        <div className="filter-grid">
          <FilterSelect
            label="Status"
            name="status_id"
            value={filters.status_id}
            onChange={updateFilter}
            items={options?.statuses}
            idKey="status_id"
            labelKey="status_name"
          />

          <FilterSelect
            label="Priority"
            name="priority_id"
            value={filters.priority_id}
            onChange={updateFilter}
            items={options?.priorities}
            idKey="priority_id"
            labelKey="priority_name"
          />

          <FilterSelect
            label="Category"
            name="category_id"
            value={filters.category_id}
            onChange={updateFilter}
            items={options?.categories}
            idKey="category_id"
            labelKey="category_name"
          />

          <FilterSelect
            label="Assigned staff"
            name="assigned_staff_id"
            value={filters.assigned_staff_id}
            onChange={updateFilter}
            items={staffMembers}
            idKey="staff_id"
            labelKey="full_name"
          />
        </div>

        <div className="filter-actions">
          <button className="secondary-button" onClick={clearFilters}>
            Clear filters
          </button>
        </div>

        {error && <p className="error-message">{error}</p>}

        {loading ? (
          <p className="muted">Loading complaints...</p>
        ) : complaints.length === 0 ? (
          <div className="empty-state">
            <h3>No complaints found</h3>
            <p className="muted">
              There are no complaints matching the selected filters.
            </p>
          </div>
        ) : (
          <div className="complaint-table-wrapper">
            <table className="complaint-table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Complaint</th>
                  <th>Category</th>
                  <th>Priority</th>
                  <th>Status</th>
                  <th>Location</th>
                  <th>Submitted</th>
                  <th></th>
                </tr>
              </thead>

              <tbody>
                {complaints.map((complaint) => (
                  <tr key={complaint.complaint_id}>
                    <td>#{complaint.complaint_id}</td>
                    <td>
                      <strong>{complaint.title}</strong>
                    </td>
                    <td>
                      {lookup.categories?.[complaint.category_id] || "—"}
                    </td>
                    <td>
                      {lookup.priorities?.[complaint.priority_id] || "—"}
                    </td>
                    <td>
                      <span className="status-badge">
                        {lookup.statuses?.[complaint.status_id] || "Unknown"}
                      </span>
                    </td>
                    <td>
                      {lookup.locations?.[complaint.location_id] || "—"}
                    </td>
                    <td>
                      {complaint.created_at
                        ? new Date(complaint.created_at).toLocaleDateString()
                        : "—"}
                    </td>
                    <td>
                      <Link
                        className="text-link"
                        to={`${isAdmin ? "/admin" : ""}/complaints/${complaint.complaint_id}`}
                      >
                        Manage
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </main>
  );
}

function SummaryCard({ label, value }) {
  return (
    <article className="summary-card">
      <p className="muted">{label}</p>
      <strong>{value}</strong>
    </article>
  );
}

function FilterSelect({
  label,
  name,
  value,
  onChange,
  items = [],
  idKey,
  labelKey,
}) {
  return (
    <label className="filter-field">
      <span>{label}</span>
      <select name={name} value={value} onChange={onChange}>
        <option value="">All</option>
        {items.map((item) => (
          <option key={item[idKey]} value={item[idKey]}>
            {item[labelKey]}
          </option>
        ))}
      </select>
    </label>
  );
}

export default StaffDashboard;