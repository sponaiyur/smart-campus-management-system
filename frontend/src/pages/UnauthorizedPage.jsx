import { Link } from "react-router-dom";

function UnauthorizedPage() {
  return (
    <main className="page-container">
      <h1>403 — Access Denied</h1>
      <p>You don't have permission to access this page.</p>
      <Link to="/">Return home</Link>
    </main>
  );
}

export default UnauthorizedPage;