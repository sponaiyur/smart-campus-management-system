import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";

import {
  getCampusLocations,
  getNavigationRoute,
} from "../services/navigation";

function StudentNavigator() {
  const [locations, setLocations] = useState([]);

  const [startLocation, setStartLocation] = useState("");
  const [destinationLocation, setDestinationLocation] = useState("");

  const [route, setRoute] = useState(null);

  const [loadingLocations, setLoadingLocations] = useState(true);
  const [loadingRoute, setLoadingRoute] = useState(false);

  const [error, setError] = useState("");

  const loadLocations = useCallback(async () => {
    try {
      setError("");

      const data = await getCampusLocations();
      setLocations(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoadingLocations(false);
    }
  }, []);

  useEffect(() => {
    loadLocations();
  }, [loadLocations]);

  async function handleFindRoute(event) {
    event.preventDefault();

    setError("");
    setRoute(null);

    if (!startLocation || !destinationLocation) {
      setError("Please select both starting point and destination.");
      return;
    }

    if (startLocation === destinationLocation) {
      setError("Starting point and destination cannot be the same.");
      return;
    }

    try {
      setLoadingRoute(true);

      const result = await getNavigationRoute(
        startLocation,
        destinationLocation
      );

      setRoute(result);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoadingRoute(false);
    }
  }

  function handleReset() {
    setStartLocation("");
    setDestinationLocation("");
    setRoute(null);
    setError("");
  }

  if (loadingLocations) {
    return (
      <main className="dashboard-page">
        <p>Loading campus locations...</p>
      </main>
    );
  }

  return (
    <main className="dashboard-page">
      <header className="dashboard-header">
        <div>
          <p className="eyebrow">STUDENT SERVICES</p>
          <h1>Student Navigator</h1>
          <p className="muted">
            Find your way around the campus.
          </p>
        </div>

        <Link to="/student" className="secondary-button">
          Back to Dashboard
        </Link>
      </header>

      <section className="panel">
        <h2>Plan Your Route</h2>
        <p className="muted">
          Select where you are and where you want to go.
        </p>

        <form onSubmit={handleFindRoute} className="navigator-form">
          <div className="filter-grid">
            <label className="filter-field">
              <span>Starting Point</span>

              <select
                value={startLocation}
                onChange={(event) => {
                  setStartLocation(event.target.value);
                  setRoute(null);
                  setError("");
                }}
                required
              >
                <option value="">Select starting point</option>

                {locations.map((location) => (
                  <option
                    key={location.campus_location_id}
                    value={location.campus_location_id}
                  >
                    {location.name}
                  </option>
                ))}
              </select>
            </label>

            <label className="filter-field">
              <span>Destination</span>

              <select
                value={destinationLocation}
                onChange={(event) => {
                  setDestinationLocation(event.target.value);
                  setRoute(null);
                  setError("");
                }}
                required
              >
                <option value="">Select destination</option>

                {locations.map((location) => (
                  <option
                    key={location.campus_location_id}
                    value={location.campus_location_id}
                  >
                    {location.name}
                  </option>
                ))}
              </select>
            </label>
          </div>

          {error && (
            <p className="error-message" role="alert">
              {error}
            </p>
          )}

          <div className="navigator-actions">
            <button
              type="submit"
              disabled={loadingRoute || locations.length < 2}
            >
              {loadingRoute ? "Finding Route..." : "Find Route"}
            </button>

            <button
              type="button"
              className="secondary-button"
              onClick={handleReset}
            >
              Reset
            </button>
          </div>
        </form>
      </section>

      {route && (
        <section className="panel navigator-results">
          <div className="section-heading">
            <div>
              <p className="eyebrow">ROUTE FOUND</p>
              <h2>
                {route.start_location} → {route.destination}
              </h2>
            </div>
          </div>

          <div className="navigator-summary">
            <div className="summary-card">
              <p>Map distance</p>
              <strong>{route.total_distance.toFixed(1)}</strong>
              <span>Map units</span>
            </div>

            <div className="summary-card">
              <p>Turns</p>
              <strong>{route.turn_count}</strong>
              <span>Directional changes</span>
            </div>
          </div>

          <div className="navigator-path">
            <h3>Route Path</h3>

            <p>
              {route.nodes.map((node) => node.name).join(" → ")}
            </p>
          </div>

          <div className="navigator-instructions">
            <h3>Directions</h3>

            <ol>
              {route.instructions.map((instruction) => (
                <li key={`${instruction.step}-${instruction.node_id}`}>
                  <div>
                    <strong>{instruction.instruction}</strong>
                    <span>{instruction.node_id}</span>
                  </div>
                </li>
              ))}
            </ol>
          </div>
        </section>
      )}
    </main>
  );
}

export default StudentNavigator;