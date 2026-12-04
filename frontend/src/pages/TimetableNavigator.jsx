
import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { getTimetableResolution } from "../services/timetable";
import CampusMap from "../components/CampusMap";

function getCampusDateTimeLocalValue() {
  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Kolkata",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  }).formatToParts(new Date());

  const values = Object.fromEntries(
    parts.map(({ type, value }) => [type, value])
  );

  return `${values.year}-${values.month}-${values.day}T${values.hour}:${values.minute}`;
}

function formatTime(value) {
  if (!value) return "—";

  const [hours, minutes] = value.split(":");
  return `${hours}:${minutes}`;
}

function formatDate(value) {
  if (!value) return "—";

  return new Date(`${value}T12:00:00`).toLocaleDateString("en-IN", {
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "Asia/Kolkata",
  });
}

function formatDateTime(value) {
  if (!value) return "—";

  return new Intl.DateTimeFormat("en-IN", {
    dateStyle: "medium",
    timeStyle: "medium",
    timeZone: "Asia/Kolkata",
  }).format(new Date(value));
}

function getResolutionMessage(status) {
  const messages = {
    IN_CLASS: "You are currently within a scheduled class period.",
    BETWEEN_CLASSES:
      "You are between classes. Your previous class is used as the inferred starting location.",
    NO_UPCOMING_CLASS: "You have completed all scheduled classes for today.",
    BEFORE_FIRST_CLASS:
      "Your first class has not started. A starting location cannot yet be inferred.",
    NO_SOURCE: "There is no scheduled class available for navigation today.",
  };

  return messages[status] || "Your timetable has been resolved.";
}

function getNavigationMessage(status) {
  const messages = {
    NO_SOURCE: "A starting building could not be inferred from the timetable.",
    NO_DESTINATION: "There is no upcoming class to navigate to.",
    SAME_LOCATION: "Your next class is in the same building. No navigation is required.",
    LOCATION_UNAVAILABLE:
      "Navigation is unavailable because one or both class buildings are inactive or unavailable.",
    ROUTE_UNAVAILABLE:
      "The timetable is available, but no walkable route could be found between the buildings.",
    ROUTE_AVAILABLE: "A campus route is available for your next class.",
  };

  return messages[status] || "Navigation status is unavailable.";
}

function TimetableNavigator() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");

  const [activeInstructionIndex, setActiveInstructionIndex] = useState(0);

  const [mode, setMode] = useState("LIVE");
  const [simulatedDateTime, setSimulatedDateTime] = useState(
    getCampusDateTimeLocalValue
  );

  const loadTimetable = useCallback(
    async (showRefreshState = false, requestedMode = mode) => {
      try {
        setError("");

        if (showRefreshState) {
          setRefreshing(true);
        } else {
          setLoading(true);
        }

        const simulatedValue =
          requestedMode === "SIMULATION"
            ? `${simulatedDateTime}:00+05:30`
            : null;

        const result = await getTimetableResolution(simulatedValue);

        setData(result);
        setActiveInstructionIndex(0);
      } catch (err) {
        setData(null);
        setError(err.message);
      } finally {
        setLoading(false);
        setRefreshing(false);
      }
    },
    [mode, simulatedDateTime]
  );

  useEffect(() => {
    loadTimetable(false, "LIVE");
  }, []);

  const timetable = data?.timetable ?? [];
  const source = data?.current_class;
  const destination = data?.next_class;
  const route = data?.route;
  const instructions = route?.instructions ?? [];
  const activeInstruction = instructions[activeInstructionIndex];

  const sourceIsScheduledNow = source
    ? data?.resolution_status === "IN_CLASS"
    : false;

  function getSlotClass(slot) {
    if (slot.slot_id === source?.slot_id) {
      return "timetable-row timetable-source";
    }

    if (slot.slot_id === destination?.slot_id) {
      return "timetable-row timetable-destination";
    }

    return "timetable-row";
  }

  function getSlotLabel(slot) {
    if (slot.slot_id === source?.slot_id) {
      return sourceIsScheduledNow
        ? "Current / source"
        : "Inferred source";
    }

    if (slot.slot_id === destination?.slot_id) {
      return "Next class";
    }

    return "";
  }

  function handlePreviousInstruction() {
    setActiveInstructionIndex((current) => Math.max(0, current - 1));
  }

  function handleNextInstruction() {
    setActiveInstructionIndex((current) =>
      Math.min(instructions.length - 1, current + 1)
    );
  }

  function handleModeChange(nextMode) {
    setMode(nextMode);

    if (nextMode === "LIVE") {
      loadTimetable(false, "LIVE");
    }
  }

  function handleSimulationSubmit(event) {
    event.preventDefault();

    if (!simulatedDateTime) {
      setError("Please select a date and time for simulation.");
      return;
    }

    loadTimetable(true, "SIMULATION");
  }

  function handleRefresh() {
    loadTimetable(true, mode);
  }

  if (loading) {
    return (
      <main className="dashboard-page">
        <p>Loading timetable...</p>
      </main>
    );
  }

  return (
    <main className="dashboard-page">
      <header className="dashboard-header">
        <div>
          <p className="eyebrow">STUDENT SERVICES</p>
          <h1>Timetable Navigator</h1>
          <p className="muted">
            Your next campus route, determined from your timetable.
          </p>
        </div>

        <div className="dashboard-actions">
          <Link to="/student" className="secondary-button">
            Back to Dashboard
          </Link>

          <button
            type="button"
            onClick={handleRefresh}
            disabled={refreshing}
          >
            {refreshing ? "Refreshing..." : "Refresh"}
          </button>
        </div>
      </header>

      <section className="panel">
        <div className="section-heading">
          <div>
            <p className="eyebrow">RESOLUTION MODE</p>
            <h2>Choose how to resolve your timetable</h2>
          </div>
          <span className="status-badge">
            {mode === "LIVE" ? "Live mode" : "Simulation mode"}
          </span>
        </div>

        <div className="navigator-actions">
          <button
            type="button"
            className={mode === "LIVE" ? "" : "secondary-button"}
            onClick={() => handleModeChange("LIVE")}
            disabled={mode === "LIVE" && refreshing}
          >
            Live mode
          </button>

          <button
            type="button"
            className={mode === "SIMULATION" ? "" : "secondary-button"}
            onClick={() => handleModeChange("SIMULATION")}
          >
            Simulation mode
          </button>
        </div>

        {mode === "LIVE" ? (
          <p className="muted">
            The timetable is resolved using the current date and time in
            Asia/Kolkata. Use Refresh to fetch the latest result.
          </p>
        ) : (
          <form
            className="navigator-form"
            onSubmit={handleSimulationSubmit}
          >
            <div className="filter-field">
              <span htmlFor="simulated-datetime">
                Select simulation date and time
              </span>
              <input
                id="simulated-datetime"
                type="datetime-local"
                value={simulatedDateTime}
                onChange={(event) =>
                  setSimulatedDateTime(event.target.value)
                }
                required
              />
            </div>

            <p className="muted">
              The selected date determines the weekday as well as the
              timetable. The time is interpreted in Asia/Kolkata (UTC+05:30).
            </p>

            <div className="navigator-actions">
              <button type="submit" disabled={refreshing}>
                {refreshing ? "Resolving..." : "Apply simulation"}
              </button>
            </div>
          </form>
        )}
      </section>

      {error && (
        <section className="panel">
          <p className="error-message" role="alert">
            {error}
          </p>
          <button type="button" onClick={handleRefresh}>
            Retry
          </button>
        </section>
      )}

      {data && (
        <>
          <section className="panel">
            <div className="section-heading">
              <div>
                <p className="eyebrow">
                  {mode === "LIVE" ? "TODAY'S SCHEDULE" : "SIMULATED SCHEDULE"}
                </p>
                <h2>{formatDate(data.date)}</h2>
                <p className="muted">
                  Resolved at: {formatDateTime(data.current_datetime)}
                </p>
              </div>
              <div className="dashboard-actions">
                <span className="status-badge">
                    Timetable: {data.resolution_status?.replaceAll("_", " ")}
                </span>
                <span className="status-badge">
                    Navigation: {data.navigation_status?.replaceAll("_", " ")}
                </span>
                </div>
            </div>

            <p className="muted">
              {getNavigationMessage(data.navigation_status)}
            </p>

            {timetable.length === 0 ? (
              <div className="empty-state">
                <h3>No classes scheduled</h3>
                <p>There are no timetable entries for this day.</p>
              </div>
            ) : (
              <div className="complaint-table-wrapper">
                <table className="complaint-table timetable-table">
                  <thead>
                    <tr>
                      <th>Time</th>
                      <th>Class</th>
                      <th>Building</th>
                      <th>Session</th>
                      <th>Schedule Role</th>
                    </tr>
                  </thead>

                  <tbody>
                    {timetable.map((slot) => (
                      <tr
                        key={slot.slot_id}
                        className={getSlotClass(slot)}
                      >
                        <td>
                          {formatTime(slot.start_time)}–
                          {formatTime(slot.end_time)}
                        </td>
                        <td>
                          <strong>{slot.display_name}</strong>
                        </td>
                        <td>{slot.building}</td>
                        <td>{slot.session_type}</td>
                        <td>{getSlotLabel(slot) || "—"}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>

          <section className="timetable-route-summary">
            <div className="panel">
              <p className="eyebrow">INFERRED SOURCE</p>

              {source ? (
                <>
                  <h2>{source.display_name}</h2>
                  <p>{source.building}</p>
                  <p className="muted">
                    {formatTime(source.start_time)}–
                    {formatTime(source.end_time)}
                  </p>
                </>
              ) : (
                <p className="muted">No starting location inferred.</p>
              )}
            </div>

            <div className="panel">
              <p className="eyebrow">UPCOMING CLASS</p>

              {destination ? (
                <>
                  <h2>{destination.display_name}</h2>
                  <p>{destination.building}</p>
                  <p className="muted">
                    {formatTime(destination.start_time)}–
                    {formatTime(destination.end_time)}
                  </p>
                </>
              ) : (
                <p className="muted">No upcoming class.</p>
              )}
            </div>
          </section>

          {route?.nodes?.length > 0 ? (
            <section className="panel navigator-results">
              <div className="section-heading">
                <div>
                  <p className="eyebrow">SUGGESTED CAMPUS ROUTE</p>
                  <h2>
                    {route.start_location} → {route.destination}
                  </h2>
                </div>
              </div>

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

              <div className="navigator-summary">
                <div className="summary-card">
                  <p>Map distance</p>
                  <strong>{Number(route.total_distance).toFixed(1)}</strong>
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
                Distance is an approximate map-based value, not a measured
                walking distance. Follow the highlighted walkable route.
              </p>
            </section>
          ) : (
            <section className="panel">
              <h2>Navigation</h2>
              <p>{getNavigationMessage(data.navigation_status)}</p>

              {data.resolution_status === "SAME_LOCATION" && (
                <p>
                  Both sessions are in <strong>{source?.building}</strong>.
                  You do not need to change buildings.
                </p>
              )}
            </section>
          )}
        </>
      )}
    </main>
  );
}

export default TimetableNavigator;
