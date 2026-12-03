
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";

import {
  getCampusLocations,
  getNavigationRoute,
} from "../services/navigation";

import CampusMap from "../components/CampusMap";

function StudentNavigator() {
  const [locations, setLocations] = useState([]);

  const [startLocation, setStartLocation] = useState("");
  const [destinationLocation, setDestinationLocation] = useState("");

  const [route, setRoute] = useState(null);
  const [activeInstructionIndex, setActiveInstructionIndex] = useState(0);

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
    setActiveInstructionIndex(0);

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
      setActiveInstructionIndex(0);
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
    setActiveInstructionIndex(0);
    setError("");
  }

  function handleLocationChange(setter, value) {
    setter(value);
    setRoute(null);
    setActiveInstructionIndex(0);
    setError("");
  }

  function handlePreviousInstruction() {
    setActiveInstructionIndex((current) =>
      Math.max(0, current - 1)
    );
  }

  function handleNextInstruction() {
    setActiveInstructionIndex((current) =>
      Math.min(instructions.length - 1, current + 1)
    );
  }

  if (loadingLocations) {
    return (
      <main className="dashboard-page">
        <p>Loading campus locations...</p>
      </main>
    );
  }

  const instructions = route?.instructions ?? [];
  const activeInstruction = instructions[activeInstructionIndex];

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
                onChange={(event) =>
                  handleLocationChange(
                    setStartLocation,
                    event.target.value
                  )
                }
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
                onChange={(event) =>
                  handleLocationChange(
                    setDestinationLocation,
                    event.target.value
                  )
                }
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

        {/* Map and directions side by side */}
        <div className="navigator-main-layout">

          <div className="navigator-map-column">
            <CampusMap
              nodes={route.nodes}
              activeNodeId={activeInstruction?.node_id}
            />
          </div>

          <div className="navigator-directions-column">
            <div className="navigator-instructions">
              <h3>Turn-by-turn Directions</h3>

              {instructions.length > 0 ? (
                <>
                  <ol className="instruction-list">
                    {instructions.map((instruction, index) => (
                      <li
                        key={`${instruction.step}-${instruction.node_id}`}
                        className={
                          index === activeInstructionIndex
                            ? "instruction-item active"
                            : "instruction-item"
                        }
                      >
                        <button
                          type="button"
                          className="instruction-select"
                          onClick={() =>
                            setActiveInstructionIndex(index)
                          }
                          aria-current={
                            index === activeInstructionIndex
                              ? "step"
                              : undefined
                          }
                        >
                          <span className="instruction-number">
                            {instruction.step}
                          </span>

                          <span className="instruction-content">
                            <strong>{instruction.instruction}</strong>
                            <small>{instruction.node_id}</small>
                          </span>
                        </button>
                      </li>
                    ))}
                  </ol>

                  <div className="instruction-navigation">
                    <button
                      type="button"
                      className="secondary-button"
                      onClick={handlePreviousInstruction}
                      disabled={activeInstructionIndex === 0}
                    >
                      Previous
                    </button>

                    <span>
                      {activeInstructionIndex + 1} / {instructions.length}
                    </span>

                    <button
                      type="button"
                      onClick={handleNextInstruction}
                      disabled={
                        activeInstructionIndex === instructions.length - 1
                      }
                    >
                      Next
                    </button>
                  </div>
                </>
              ) : (
                <p className="muted">
                  No turn-by-turn instructions are available.
                </p>
              )}
            </div>
          </div>

        </div>

        {/* Route summary */}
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

          <div className="summary-card">
            <p>Route stops</p>
            <strong>{route.nodes.length}</strong>
            <span>Start, junctions and destination</span>
          </div>
        </div>

        <p className="navigator-disclaimer">
          Distance is an approximate map-based value, not a
          measured walking distance. Follow the highlighted
          walkable route.
        </p>

        <div className="navigator-path">
          <h3>Route Path</h3>
          <p>
            {route.nodes.map((node) => node.name).join(" → ")}
          </p>
        </div>

      </section>
    )}
    </main>
  );
}

export default StudentNavigator;
