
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

  const instructions = route?.instructions ?? [];
  const activeInstruction = instructions[activeInstructionIndex];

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
      <main className="campus-navigator-page">
        <div className="campus-nav-loading">
          <div className="campus-nav-loader"></div>
          <p>Loading campus locations...</p>
        </div>
      </main>
    );
  }

  return (
    <main className="campus-navigator-page">
      <header className="campus-nav-topbar">
        <div className="campus-nav-brand">
          <div className="campus-nav-brand-icon">SC</div>
          <div>
            <h2>Smart Campus</h2>
            <span>STUDENT PORTAL</span>
          </div>
        </div>

        <nav className="campus-nav-menu">
          <Link to="/student">Dashboard</Link>
          <Link to="/student/navigator" className="active">
            Campus Navigator
          </Link>
          <Link to="/student/timetable">Timetable</Link>
        </nav>

        <Link to="/student" className="campus-nav-back">
          Back to Dashboard
        </Link>
      </header>

      <div className="campus-nav-content">
        <section className="campus-nav-hero">
          <div>
            <span className="campus-nav-eyebrow">STUDENT SERVICES</span>
            <h1>Student Navigator</h1>
            <p>
              Find your way around campus with simple, step-by-step
              directions.
            </p>
          </div>

          <div className="campus-nav-hero-icon">⌖</div>
        </section>

        <section className="campus-nav-planner">
          <div className="campus-nav-section-heading">
            <span className="campus-nav-eyebrow">CAMPUS DIRECTIONS</span>
            <h2>Plan Your Route</h2>
            <p>
              Select where you are and where you want to go.
            </p>
          </div>

          <form
            onSubmit={handleFindRoute}
            className="campus-nav-form"
          >
            <div className="campus-nav-fields">
              <label className="campus-nav-field">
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

              <div className="campus-nav-swap-icon">→</div>

              <label className="campus-nav-field">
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
              <p className="campus-nav-error" role="alert">
                {error}
              </p>
            )}

            <div className="campus-nav-actions">
              <button
                type="submit"
                className="campus-nav-primary"
                disabled={loadingRoute || locations.length < 2}
              >
                {loadingRoute ? "Finding Route..." : "Find Route →"}
              </button>

              <button
                type="button"
                className="campus-nav-reset"
                onClick={handleReset}
              >
                Reset
              </button>
            </div>
          </form>
        </section>

        {route && (
          <section className="campus-nav-results">
            <div className="campus-nav-section-heading">
              <span className="campus-nav-eyebrow">ROUTE FOUND</span>
              <h2>
                {route.start_location} → {route.destination}
              </h2>
              <p>Your campus route is ready. Follow the directions below.</p>
            </div>

            <div className="campus-nav-main-layout">
              <div className="campus-nav-map-panel">
                <div className="campus-nav-panel-heading">
                  <h3>Campus Route Map</h3>
                  <span>Highlighted route</span>
                </div>

                <div className="campus-nav-map">
                  <CampusMap
                    nodes={route.nodes}
                    activeNodeId={activeInstruction?.node_id}
                  />
                </div>
              </div>

              <div className="campus-nav-directions-panel">
                <div className="campus-nav-panel-heading">
                  <h3>Turn-by-turn Directions</h3>
                  <span>{instructions.length} steps</span>
                </div>

                {instructions.length > 0 ? (
                  <>
                    <ol className="campus-nav-instruction-list">
                      {instructions.map((instruction, index) => (
                        <li
                          key={`${instruction.step}-${instruction.node_id}`}
                          className={
                            index === activeInstructionIndex
                              ? "campus-nav-instruction active"
                              : "campus-nav-instruction"
                          }
                        >
                          <button
                            type="button"
                            onClick={() =>
                              setActiveInstructionIndex(index)
                            }
                            aria-current={
                              index === activeInstructionIndex
                                ? "step"
                                : undefined
                            }
                          >
                            <span className="campus-nav-step-number">
                              {instruction.step}
                            </span>
                            <span className="campus-nav-step-text">
                              <strong>{instruction.instruction}</strong>
                              <small>{instruction.node_id}</small>
                            </span>
                          </button>
                        </li>
                      ))}
                    </ol>

                    <div className="campus-nav-step-controls">
                      <button
                        type="button"
                        className="campus-nav-reset"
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
                        className="campus-nav-primary"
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
                  <p className="campus-nav-muted">
                    No turn-by-turn instructions are available.
                  </p>
                )}
              </div>
            </div>

            <div className="campus-nav-summary">
              <div className="campus-nav-summary-card">
                <span>MAP DISTANCE</span>
                <strong>{route.total_distance.toFixed(1)}</strong>
                <small>Map units</small>
              </div>

              <div className="campus-nav-summary-card">
                <span>TURNS</span>
                <strong>{route.turn_count}</strong>
                <small>Directional changes</small>
              </div>

              <div className="campus-nav-summary-card">
                <span>ROUTE STOPS</span>
                <strong>{route.nodes.length}</strong>
                <small>Start, junctions and destination</small>
              </div>
            </div>

            <p className="campus-nav-disclaimer">
              Distance is an approximate map-based value, not a
              measured walking distance. Follow the highlighted
              walkable route.
            </p>

            <div className="campus-nav-path">
              <h3>Route Path</h3>
              <p>
                {route.nodes.map((node) => node.name).join(" → ")}
              </p>
            </div>
          </section>
        )}

        {!route && (
          <section className="campus-nav-empty">
            <div className="campus-nav-empty-icon">⌖</div>
            <h3>Ready to explore your campus?</h3>
            <p>
              Choose a starting point and destination above to discover
              your route.
            </p>
          </section>
        )}

        <footer className="campus-nav-footer">
          Smart Campus Management System · Student Navigator
        </footer>
      </div>
    </main>
  );
}

export default StudentNavigator;
