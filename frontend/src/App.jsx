import { Routes, Route, Navigate } from "react-router-dom";
import { useAuth } from "./context/AuthContext";

import ProtectedRoute from "./components/ProtectedRoute";
import LoginPage from "./pages/LoginPage";
import RegisterPage from "./pages/RegisterPage";
import UnauthorizedPage from "./pages/UnauthorizedPage";
import StudentDashboard from "./pages/StudentDashboard";
import ComplaintDetails from "./pages/ComplaintDetails";
import StaffDashboard from "./pages/StaffDashboard";
import ComplaintManagementDetails from "./pages/ComplaintManagementDetails";
import StudentNavigator from "./pages/StudentNavigator";
import TimetableNavigator from "./pages/TimetableNavigator";

import "./App.css";

function HomePage() {
  const { user, loading } = useAuth();

  if (loading) {
    return <main className="page-container">Loading...</main>;
  }

  if (user) {
    return <Navigate to={getDashboardPath(user.roles)} replace />;
  }

  return (
    <main className="page-container">
      <h1>Smart Campus Management System</h1>
      <p>Welcome to the Smart Campus platform.</p>
      <a href="/login">Login</a>
    </main>
  );
}

function getDashboardPath(roles) {
  if (roles.includes("ADMIN")) return "/admin";
  if (roles.includes("STAFF")) return "/staff";
  if (roles.includes("STUDENT")) return "/student";

  return "/unauthorized";
}

function NotFound() {
  return (
    <main className="page-container">
      <h1>404 — Page not found</h1>
    </main>
  );
}

function App() {
  return (
    <Routes>
      <Route path="/" element={<HomePage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/unauthorized" element={<UnauthorizedPage />} />

      {/* Student routes */}
      <Route element={<ProtectedRoute allowedRoles={["STUDENT"]} />}>
        <Route path="/student" element={<StudentDashboard />} />

        <Route
          path="/student/complaints/:complaintId"
          element={<ComplaintDetails />}
        />

        <Route
          path="/student/navigator"
          element={<StudentNavigator />}
        />

        <Route
          path="/student/timetable"
          element={<TimetableNavigator />}
        />
      </Route>

      {/* Staff routes */}
      <Route element={<ProtectedRoute allowedRoles={["STAFF"]} />}>
        <Route path="/staff" element={<StaffDashboard />} />
        <Route
          path="/complaints/:complaintId"
          element={<ComplaintManagementDetails />}
        />
      </Route>

      {/* Admin routes */}
      <Route element={<ProtectedRoute allowedRoles={["ADMIN"]} />}>
        <Route path="/admin" element={<StaffDashboard />} />
        <Route
          path="/admin/complaints/:complaintId"
          element={<ComplaintManagementDetails />}
        />
      </Route>

      <Route path="/404" element={<NotFound />} />
      <Route path="*" element={<Navigate to="/404" replace />} />
    </Routes>
  );
}

export default App;