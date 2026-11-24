import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { useAuth } from "../context/AuthContext";
import {
  assignComplaint,
  getAssignmentHistory,
  getComplaint,
  getComplaintActivity,
  getComplaintOptions,
  getStaffOptions,
  updateComplaintStatus,
} from "../services/complaint";

function ComplaintManagementDetails() {
  const { complaintId } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();

  const [complaint, setComplaint] = useState(null);
  const [activity, setActivity] = useState([]);
  const [assignments, setAssignments] = useState([]);
  const [staffMembers, setStaffMembers] = useState([]);
  const [options, setOptions] = useState(null);

  const [selectedStaff, setSelectedStaff] = useState("");
  const [selectedStatus, setSelectedStatus] = useState("");

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const loadComplaint = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const [
        complaintData,
        activityData,
        assignmentData,
        staffData,
        lookupData,
      ] = await Promise.all([
        getComplaint(complaintId),
        getComplaintActivity(complaintId),
        getAssignmentHistory(complaintId),
        getStaffOptions(),
        getComplaintOptions(),
      ]);

      setComplaint(complaintData);
      setActivity(activityData);
      setAssignments(assignmentData);
      setStaffMembers(staffData);
      setOptions(lookupData);

      const activeAssignment = assignmentData.find(
        (assignment) => !assignment.unassigned_at
      );

      setSelectedStaff(
        activeAssignment?.assignee_staff_id?.toString() || ""
      );

      const currentStatus = lookupData.statuses?.find(
        (item) => item.status_id === complaintData.status_id
      );

      setSelectedStatus(currentStatus?.status_name || "");
    } catch (err) {
      setError(err.message || "Unable to load complaint.");
    } finally {
      setLoading(false);
    }
  }, [complaintId]);

  useEffect(() => {
    loadComplaint();
  }, [loadComplaint]);

  function getLookupName(collection, idKey, nameKey, id) {
    const item = collection?.find(
      (entry) => Number(entry[idKey]) === Number(id)
    );

    return item?.[nameKey] || "—";
  }

  async function handleAssignment(event) {
    event.preventDefault();
    setError("");
    setSuccess("");

    if (!selectedStaff) {
      setError("Select a staff member first.");
      return;
    }

    setSaving(true);

    try {
      await assignComplaint(complaintId, selectedStaff);
      setSuccess("Complaint assignment updated.");
      await loadComplaint();
    } catch (err) {
      setError(err.message || "Unable to update assignment.");
    } finally {
      setSaving(false);
    }
  }

  async function handleStatusUpdate(event) {
    event.preventDefault();
    setError("");
    setSuccess("");

    if (!selectedStatus) {
      setError("Select a status.");
      return;
    }

    setSaving(true);

    try {
      await updateComplaintStatus(complaintId, selectedStatus);
      setSuccess("Complaint status updated.");
      await loadComplaint();
    } catch (err) {
      setError(err.message || "Unable to update status.");
    } finally {
      setSaving(false);
    }
  }

  if (loading) {
    return <main className="page-container">Loading complaint...</main>;
  }

  if (!complaint) {
    return (
      <main className="page-container">
        <p className="error-message">{error || "Complaint not found."}</p>
        <Link to="/staff">Back to queue</Link>
      </main>
    );
  }

  const isAdmin = user?.roles?.includes("ADMIN");
  const dashboardPath = isAdmin ? "/admin" : "/staff";

  const activeAssignment = assignments.find(
    (assignment) => !assignment.unassigned_at
  );

  return (
    <main className="page-container dashboard-page">
      <div className="back-link-row">
        <Link to={dashboardPath} className="text-link">
          ← Back to complaint queue
        </Link>
      </div>

      <header className="dashboard-header">
        <div>
          <p className="eyebrow">COMPLAINT #{complaint.complaint_id}</p>
          <h1>{complaint.title}</h1>
          <p className="muted">
            Submitted{" "}
            {new Date(complaint.created_at).toLocaleString()}
          </p>
        </div>
      </header>

      {error && <p className="error-message">{error}</p>}
      {success && <p className="success-message">{success}</p>}

      <div className="details-grid">
        <section className="panel">
          <h2>Complaint details</h2>

          <div className="detail-fields">
            <DetailField
              label="Category"
              value={getLookupName(
                options?.categories,
                "category_id",
                "category_name",
                complaint.category_id
              )}
            />
            <DetailField
              label="Priority"
              value={getLookupName(
                options?.priorities,
                "priority_id",
                "priority_name",
                complaint.priority_id
              )}
            />
            <DetailField
              label="Status"
              value={getLookupName(
                options?.statuses,
                "status_id",
                "status_name",
                complaint.status_id
              )}
            />
            <DetailField
              label="Location"
              value={getLookupName(
                options?.locations,
                "location_id",
                "location_name",
                complaint.location_id
              )}
            />
            <DetailField
              label="Student ID"
              value={complaint.created_by_student_id}
            />
          </div>

          <div className="description-block">
            <h3>Description</h3>
            <p>{complaint.description}</p>
          </div>
        </section>

        <div className="management-column">
          <section className="panel">
            <h2>Assignment</h2>

            <p className="muted">
              {activeAssignment
                ? `Currently assigned to staff ID ${activeAssignment.assignee_staff_id}`
                : "This complaint is currently unassigned."}
            </p>

            <form onSubmit={handleAssignment} className="management-form">
              <label htmlFor="assigned-staff">Assign to staff</label>
              <select
                id="assigned-staff"
                value={selectedStaff}
                onChange={(event) => setSelectedStaff(event.target.value)}
              >
                <option value="">Select staff member</option>
                {staffMembers.map((staff) => (
                  <option key={staff.staff_id} value={staff.staff_id}>
                    {staff.full_name} — {staff.designation}
                  </option>
                ))}
              </select>

              <button type="submit" disabled={saving || !selectedStaff}>
                {saving ? "Saving..." : "Assign / Reassign"}
              </button>
            </form>
          </section>

          <section className="panel">
            <h2>Update status</h2>

            <form onSubmit={handleStatusUpdate} className="management-form">
              <label htmlFor="complaint-status">New status</label>
              <select
                id="complaint-status"
                value={selectedStatus}
                onChange={(event) => setSelectedStatus(event.target.value)}
              >
                <option value="">Select status</option>
                {(options?.statuses || []).map((item) => (
                  <option key={item.status_id} value={item.status_name}>
                    {item.status_name}
                  </option>
                ))}
              </select>

              <button type="submit" disabled={saving || !selectedStatus}>
                {saving ? "Saving..." : "Update status"}
              </button>
            </form>
          </section>
        </div>
      </div>

      <section className="panel">
        <h2>Assignment history</h2>

        {assignments.length === 0 ? (
          <p className="muted">No assignment history available.</p>
        ) : (
          <div className="timeline">
            {assignments.map((assignment) => (
              <article
                className="timeline-item"
                key={assignment.assignment_id}
              >
                <strong>
                  Staff ID {assignment.assignee_staff_id}
                  {assignment.unassigned_at
                    ? " — Previous assignment"
                    : " — Current assignment"}
                </strong>
                <p className="muted">
                  Assigned:{" "}
                  {new Date(assignment.assigned_at).toLocaleString()}
                </p>
                {assignment.unassigned_at && (
                  <p className="muted">
                    Unassigned:{" "}
                    {new Date(assignment.unassigned_at).toLocaleString()}
                  </p>
                )}
                <p className="muted">
                  Assigned by user ID {assignment.assigned_by_user_id}
                </p>
              </article>
            ))}
          </div>
        )}
      </section>

      <section className="panel">
        <h2>Activity timeline</h2>

        {activity.length === 0 ? (
          <p className="muted">No activity recorded.</p>
        ) : (
          <div className="timeline">
            {activity.map((event, index) => (
              <article className="timeline-item" key={event._id || index}>
                <strong>{formatEventName(event.event_type)}</strong>
                <p className="muted">
                  {event.timestamp
                    ? new Date(event.timestamp).toLocaleString()
                    : "Timestamp unavailable"}
                </p>
                <p className="muted">
                  Actor user ID: {event.actor_user_id}
                </p>

                {event.metadata &&
                  Object.entries(event.metadata).map(([key, value]) => (
                    <p key={key} className="activity-metadata">
                      <span>{formatEventName(key)}:</span>{" "}
                      {String(value ?? "—")}
                    </p>
                  ))}
              </article>
            ))}
          </div>
        )}
      </section>
    </main>
  );
}

function DetailField({ label, value }) {
  return (
    <div className="detail-field">
      <span>{label}</span>
      <strong>{value ?? "—"}</strong>
    </div>
  );
}

function formatEventName(value = "") {
  return value
    .replaceAll("_", " ")
    .toLowerCase()
    .replace(/\b\w/g, (character) => character.toUpperCase());
}

export default ComplaintManagementDetails;