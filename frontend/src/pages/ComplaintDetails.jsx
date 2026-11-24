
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
        setError(err.message);
      } finally {
        setLoading(false);
      }
    }

    loadDetails();
  }, [complaintId]);

  if (loading) {
    return <main className="page-container">Loading complaint...</main>;
  }

  if (error) {
    return (
      <main className="page-container">
        <p role="alert">{error}</p>
        <Link to="/student">Back to Dashboard</Link>
      </main>
    );
  }

  if (!complaint) {
    return <main className="page-container">Complaint not found.</main>;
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

  function formatEventName(eventType) {
    return eventType
      .replaceAll("_", " ")
      .toLowerCase()
      .replace(/\b\w/g, (char) => char.toUpperCase());
  }

  return (
    <main className="page-container">
      <Link to="/student">← Back to Dashboard</Link>

      <section className="complaint-detail">
        <h1>{complaint.title}</h1>

        <p>{complaint.description}</p>

        <p>
          <strong>Complaint ID:</strong> {complaint.complaint_id}
        </p>

        <p>
          <strong>Category:</strong>{" "}
          {category?.category_name ?? "Unknown"}
        </p>

        <p>
          <strong>Location:</strong>{" "}
          {location?.location_name ?? "Unknown"}
        </p>

        <p>
          <strong>Priority:</strong>{" "}
          {priority?.priority_name ?? "Unknown"}
        </p>

        <p>
          <strong>Status:</strong>{" "}
          {status?.status_name ?? "Unknown"}
        </p>

        <p>
          <strong>Submitted:</strong>{" "}
          {new Date(complaint.created_at).toLocaleString()}
        </p>

        {complaint.resolved_at && (
          <p>
            <strong>Resolved:</strong>{" "}
            {new Date(complaint.resolved_at).toLocaleString()}
          </p>
        )}
      </section>

      <section className="activity-section">
        <h2>Activity Timeline</h2>

        {activity.length === 0 ? (
          <p>No activity recorded yet.</p>
        ) : (
          <div className="activity-list">
            {activity.map((event, index) => (
              <article
                className="activity-item"
                key={`${event.event_type}-${event.timestamp}-${index}`}
              >
                <h3>{formatEventName(event.event_type)}</h3>

                <p>
                  {new Date(event.timestamp).toLocaleString()}
                </p>

                <p>Actor ID: {event.actor_user_id}</p>

                {event.metadata &&
                  Object.keys(event.metadata).length > 0 && (
                    <pre>
                      {JSON.stringify(event.metadata, null, 2)}
                    </pre>
                  )}
              </article>
            ))}
          </div>
        )}
      </section>
    </main>
  );
}

export default ComplaintDetails;
