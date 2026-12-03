
function CampusMap({ nodes, activeNodeId }) {
  const MAP_WIDTH = 1470;
  const MAP_HEIGHT = 1050;

  if (!nodes || nodes.length === 0) {
    return null;
  }

  const points = nodes
    .map((node) => `${node.x * MAP_WIDTH},${node.y * MAP_HEIGHT}`)
    .join(" ");

  const start = nodes[0];
  const destination = nodes[nodes.length - 1];
  const intermediateNodes = nodes.slice(1, -1);

  const activeNode = nodes.find(
    (node) => node.node_id === activeNodeId
  );

  return (
    <section className="campus-map-section">
      <div className="campus-map-heading">
        <h3>Campus Route Map</h3>
        <p>
          Select a direction below to highlight its location on the map.
        </p>
      </div>

      <div className="campus-map-container">
        <img
          src="/maps/rvce-map.png"
          alt="RV College of Engineering campus map"
          className="campus-map-image"
        />

        <svg
          className="campus-map-overlay"
          viewBox={`0 0 ${MAP_WIDTH} ${MAP_HEIGHT}`}
          preserveAspectRatio="none"
          role="img"
          aria-label="Calculated campus route"
        >
          {/* Route line */}
          <polyline
            points={points}
            fill="none"
            stroke="#2563eb"
            strokeWidth="12"
            strokeLinecap="round"
            strokeLinejoin="round"
          />

          {/* Intermediate junctions */}
          {intermediateNodes.map((node) => (
            <circle
              key={node.node_id}
              cx={node.x * MAP_WIDTH}
              cy={node.y * MAP_HEIGHT}
              r="13"
              fill="#ffffff"
              stroke="#2563eb"
              strokeWidth="6"
            >
              <title>{node.name}</title>
            </circle>
          ))}

          {/* Starting point */}
          <circle
            cx={start.x * MAP_WIDTH}
            cy={start.y * MAP_HEIGHT}
            r="20"
            fill="#16a34a"
            stroke="#ffffff"
            strokeWidth="5"
          >
            <title>Start: {start.name}</title>
          </circle>

          {/* Destination */}
          <circle
            cx={destination.x * MAP_WIDTH}
            cy={destination.y * MAP_HEIGHT}
            r="20"
            fill="#dc2626"
            stroke="#ffffff"
            strokeWidth="5"
          >
            <title>Destination: {destination.name}</title>
          </circle>

          {/* Active instruction marker */}
          {activeNode && (
            <circle
              cx={activeNode.x * MAP_WIDTH}
              cy={activeNode.y * MAP_HEIGHT}
              r="34"
              fill="none"
              stroke="#f59e0b"
              strokeWidth="8"
              strokeDasharray="12 7"
            >
              <title>Selected: {activeNode.name}</title>
            </circle>
          )}

          {/* Start and destination labels */}
          <text
            x={start.x * MAP_WIDTH + 28}
            y={start.y * MAP_HEIGHT - 25}
            className="map-marker-label"
          >
            START
          </text>

          <text
            x={destination.x * MAP_WIDTH + 28}
            y={destination.y * MAP_HEIGHT - 25}
            className="map-marker-label"
          >
            DESTINATION
          </text>
        </svg>
      </div>

      <div className="campus-map-legend">
        <span>
          <i className="map-legend-dot map-start" />
          Starting point
        </span>

        <span>
          <i className="map-legend-dot map-junction" />
          Junction
        </span>

        <span>
          <i className="map-legend-dot map-destination" />
          Destination
        </span>

        <span>
          <i className="map-legend-dot map-active" />
          Selected instruction
        </span>
      </div>
    </section>
  );
}

export default CampusMap;
