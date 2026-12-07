
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import {
  getComplaint,
  getComplaintActivity,
  getComplaintOptions,
} from "../services/complaint";

function ComplaintDetails() {
  const { complaintId } = useParams();

  const [complaint, setComplaint] = useState(null);
  const [activity, setActivity] = useState([]);
  const [options, setOptions] = useState({
    categories: [],
    locations: [],
    priorities: [],
    statuses: [],
  });

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    async function loadDetails() {
      setLoading(true);
      setError("");

      try {
        const [complaintData, activityData, optionData] =
          await Promise.all([
            getComplaint(complaintId),
            getComplaintActivity(complaintId),
            getComplaintOptions(),
          ]);

        setComplaint(complaintData);
        setActivity(activityData);
        setOptions(optionData);
      } catch (err) {
        setError(err.message || "Unable to load complaint details.");
      } finally {
        setLoading(false);
      }
    }

    loadDetails();
  }, [complaintId]);

  function formatEventName(eventType) {
    return String(eventType || "Update")
      .replaceAll("_", " ")
      .toLowerCase()
      .replace(/\b\w/g, (char) => char.toUpperCase());
  }

  function formatDate(value) {
    if (!value) return "—";

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) return "—";

    return date.toLocaleString("en-IN", {
      dateStyle: "medium",
      timeStyle: "short",
    });
  }

  if (loading) {
    return (
      <main className="complaint-details-page">
        <div className="complaint-loading">
          <div className="complaint-loader"></div>
          <p>Loading complaint details...</p>
        </div>
      </main>
    );
  }

  if (error) {
    return (
      <main className="complaint-details-page">
        <div className="complaint-message-card">
          <h2>Unable to load complaint</h2>
          <p role="alert">{error}</p>

          <Link to="/student" className="complaint-back-button">
            Back to Dashboard
          </Link>
        </div>
      </main>
    );
  }

  if (!complaint) {
    return (
      <main className="complaint-details-page">
        <div className="complaint-message-card">
          <h2>Complaint not found</h2>
          <p>The requested complaint could not be found.</p>

          <Link to="/student" className="complaint-back-button">
            Back to Dashboard
          </Link>
        </div>
      </main>
    );
  }

  const category = options.categories.find(
    (item) => item.category_id === complaint.category_id
  );

  const location = options.locations.find(
    (item) => item.location_id === complaint.location_id
  );

  const priority = options.priorities.find(
    (item) => item.priority_id === complaint.priority_id
  );

  const status = options.statuses.find(
    (item) => item.status_id === complaint.status_id
  );

  return (
    <main className="complaint-details-page">

      {/* Header */}

      <header className="complaint-details-header">
        <div className="complaint-brand">
          <div className="complaint-brand-icon">SC</div>

          <div>
            <h2>Smart Campus</h2>
            <p>Student Services Portal</p>
          </div>
        </div>

        <Link to="/student" className="complaint-header-link">
          Back to Dashboard
        </Link>
      </header>

      <div className="complaint-details-content">

        {/* Page Heading */}

        <div className="complaint-page-heading">
          <div>
            <p className="complaint-eyebrow">STUDENT SERVICES</p>
            <h1>Complaint Details</h1>

            <p>
              View your complaint information and track its progress.
            </p>
          </div>

          <Link to="/student" className="complaint-back-button">
            ← Dashboard
          </Link>
        </div>

        {/* Complaint Information */}

        <section className="complaint-overview-card">
          <div className="complaint-overview-top">
            <div>
              <p className="complaint-eyebrow">
                COMPLAINT INFORMATION
              </p>

              <h2>{complaint.title}</h2>

              <p className="complaint-id">
                Complaint ID: {complaint.complaint_id}
              </p>
            </div>

            <span className="complaint-status-badge">
              {status?.status_name ?? "Unknown"}
            </span>
          </div>

          <div className="complaint-description">
            <h3>Description</h3>
            <p>{complaint.description}</p>
          </div>

          {/* Complaint Details Grid */}

          <div className="complaint-information-grid">
            <div className="complaint-information-item">
              <span>Category</span>
              <strong>
                {category?.category_name ?? "Unknown"}
              </strong>
            </div>

            <div className="complaint-information-item">
              <span>Location</span>
              <strong>
                {location?.location_name ?? "Unknown"}
              </strong>
            </div>

            <div className="complaint-information-item">
              <span>Priority</span>
              <strong>
                {priority?.priority_name ?? "Unknown"}
              </strong>
            </div>

            <div className="complaint-information-item">
              <span>Current Status</span>
              <strong>
                {status?.status_name ?? "Unknown"}
              </strong>
            </div>

            <div className="complaint-information-item">
              <span>Submitted On</span>
              <strong>
                {formatDate(complaint.created_at)}
              </strong>
            </div>

            {complaint.resolved_at && (
              <div className="complaint-information-item">
                <span>Resolved On</span>
                <strong>
                  {formatDate(complaint.resolved_at)}
                </strong>
              </div>
            )}
          </div>
        </section>

        {/* Activity Timeline */}

        <section className="complaint-activity-card">
          <div className="complaint-activity-heading">
            <div>
              <p className="complaint-eyebrow">
                COMPLAINT PROGRESS
              </p>

              <h2>Activity Timeline</h2>

              <p>
                Follow the updates made to your complaint.
              </p>
            </div>

            <div className="complaint-activity-count">
              {activity.length}{" "}
              {activity.length === 1 ? "Update" : "Updates"}
            </div>
          </div>

          {activity.length === 0 ? (
            <div className="complaint-empty-activity">
              <div className="complaint-empty-icon">i</div>

              <h3>No activity yet</h3>

              <p>
                Updates will appear here when activity is recorded
                for your complaint.
              </p>
            </div>
          ) : (
            <div className="complaint-timeline">
              {activity.map((event, index) => (
                <article
                  className="complaint-timeline-item"
                  key={`${event.event_type}-${event.timestamp}-${index}`}
                >
                  <div className="complaint-timeline-marker">
                    <span></span>
                  </div>

                  <div className="complaint-timeline-content">
                    <div className="complaint-event-top">
                      <h3>
                        {formatEventName(event.event_type)}
                      </h3>

                      <span>
                        {formatDate(event.timestamp)}
                      </span>
                    </div>

                    <p className="complaint-actor">
                      Actor ID: {event.actor_user_id}
                    </p>

                    {event.metadata &&
                      Object.keys(event.metadata).length > 0 && (
                        <pre className="complaint-metadata">
                          {JSON.stringify(
                            event.metadata,
                            null,
                            2
                          )}
                        </pre>
                      )}
                  </div>
                </article>
              ))}
            </div>
          )}
        </section>

        {/* Footer */}

        <div className="complaint-footer">
          <Link to="/student" className="complaint-back-button">
            ← Back to Dashboard
          </Link>

          <p>Smart Campus Management System</p>
        </div>
      </div>
    </main>
  );
}

export default ComplaintDetails;
