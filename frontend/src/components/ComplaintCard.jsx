
import { Link } from "react-router-dom";

function ComplaintCard({ complaint, options }) {
  const status = options.statuses.find(
    (item) => item.status_id === complaint.status_id
  );

  const priority = options.priorities.find(
    (item) => item.priority_id === complaint.priority_id
  );

  const category = options.categories.find(
    (item) => item.category_id === complaint.category_id
  );

  return (
    <article className="complaint-card">
      <h3>{complaint.title}</h3>

      <p>{complaint.description}</p>

      <p>
        <strong>Category:</strong>{" "}
        {category?.category_name ?? "Unknown"}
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

      <Link to={`/student/complaints/${complaint.complaint_id}`}>
        View Details
      </Link>
    </article>
  );
}

export default ComplaintCard;
