# Student Navigator — Design Document (Initial)

**Project:** Smart Campus Management System  
**Module:** Student Navigator  
**Status:** Design baseline — implementation not started  
**Map reference:** `rvce map.pdf` (single-page RVCE campus map)

## 1. Purpose

The Student Navigator will help students find walking routes between campus buildings and other mapped locations. Given a starting location and a destination, the system calculates a route through the campus path network and presents step-by-step directions, including the number of turns.

The initial implementation is a **map-based, graph-driven navigation system**. It does not depend on live GPS positioning.

## 2. Confirmed design decisions

| Area | Decision |
|---|---|
| Starting point | Student manually selects a building or known campus location |
| Routing objective | Balanced route: consider both walking distance and number of turns |
| Map presentation | Use the original RVCE map as the background and overlay the calculated route using SVG |
| Path assumptions | Paths shown on the supplied map are considered walkable for the initial implementation |
| GPS | Not required for the initial version |
| Map recreation | Not required; retain the supplied map image as the visual base |

The map does not explicitly represent stairs, ramps, or all accessibility characteristics. These are known limitations and must not be inferred by the routing engine.

## 3. Scope

### In scope
- Navigate between mapped campus locations.
- Allow the student to select a starting location and destination.
- Model the walkable campus network as a graph.
- Calculate a route using distance and turn considerations.
- Generate step-by-step directional instructions.
- Calculate and display the route's turn count.
- Display the original campus map with the selected route highlighted.
- Keep navigation data separate from the routing implementation.

### Out of scope for the initial version
- Live GPS tracking or continuous location updates.
- Automatic rerouting based on a student's live position.
- Indoor navigation.
- Guaranteed accessibility-aware routing.
- Automatic extraction of a complete pedestrian graph from the PDF.
- Real-time path closures or crowd-aware routing.

## 4. Map interpretation and digitization

The supplied RVCE map contains 28 numbered locations in its legend, including academic departments, the library, food court, hostel, workshops, the metro station and other campus facilities.

The map will be used as the visual reference and background layer. Its walkable paths will be digitized into structured graph data once, rather than interpreted dynamically for each route request.

### 4.1 Graph nodes

The graph requires more than one node per building. Nodes should represent:
- Path intersections and junctions.
- T-junctions and branching points.
- Significant bends where a direction instruction may be needed.
- Path endpoints.
- Building entrances and other destination access points.

Each node will have a stable identifier and map-relative coordinates.

### 4.2 Graph edges

An edge represents a walkable connection between two nodes. Each edge should record:
- Source node.
- Destination node.
- Approximate path distance.
- Whether travel is permitted in both directions.
- Useful path metadata needed for routing or display.

The graph should represent actual connections visible on the map. It should not introduce connections merely because two buildings appear close together.

### 4.3 Building entrances

A campus location should be associated with one or more entrance nodes. This separates the user-facing destination (for example, a department or the library) from the underlying path network.

Where a building has multiple usable entrances, the model should allow more than one entrance node. The routing engine can then select an appropriate access point based on the route.

### 4.4 Map-relative coordinates

Node coordinates will initially be stored in the coordinate system of the map image (for example, image pixels or normalized coordinates).

These coordinates are for graph geometry and SVG rendering. They are **not GPS latitude/longitude coordinates**.

The original map image must be displayed using a consistent aspect ratio and scaling transformation so that the SVG route overlay remains aligned with the paths and nodes.

## 5. Routing approach

### 5.1 Graph search

Represent the campus network as a weighted graph. A shortest-path algorithm such as Dijkstra's algorithm is suitable for the initial campus-sized network.

Ordinary shortest-path routing only optimizes distance. It does not inherently minimize turns.

### 5.2 Balanced distance-and-turn objective

The initial routing objective is to balance walking distance and the number of turns.

A candidate cost function is:

`route_cost = total_distance + turn_penalty * turn_count`

Where:
- `total_distance` is the sum of distances of traversed edges.
- `turn_count` is the number of meaningful direction changes.
- `turn_penalty` controls how strongly the optimizer prefers fewer turns.

The turn penalty must be calibrated using representative campus routes. It should not be selected arbitrarily and then treated as a validated optimum.

An alternative is lexicographic optimization, but the weighted cost is the proposed initial approach because it exposes a tunable balance between distance and turns.

### 5.3 Turn-aware search state

To calculate turn costs correctly, the routing search must know the direction of arrival at the current node. Therefore, the search state should include the previous edge or previous node, rather than only the current node.

At a junction, compare incoming and outgoing path-segment vectors to estimate the direction change. Use configurable angular thresholds to classify movement as straight, left, right or U-turn. Additional categories can be introduced if the map geometry and instruction design warrant them.

The exact thresholds and instruction categories should be finalized during implementation and validated against routes on the map.

### 5.4 Direction generation

After a route is calculated, convert its sequence of edges into human-readable instructions.

Example format (illustrative only):
1. Exit the starting building.
2. Continue straight to the next junction.
3. Turn right.
4. Continue along the path.
5. Turn left towards the destination entrance.

The system should display the total turn count alongside the directions. Distances and directions must be based on the digitized graph; illustrative values must not be presented as measured campus facts.

## 6. Proposed data model

The navigation network can be stored in the existing MySQL database. The initial logical model consists of the following entities.

### `campus_locations`

Represents user-facing destinations and points of interest. Possible fields:
- `location_id`
- `name`
- `location_type`
- Other display metadata as required

### `navigation_nodes`

Represents junctions, bends, entrances and path endpoints. Possible fields:
- `node_id`
- `node_name`
- `x_coordinate`
- `y_coordinate`
- `node_type`

Coordinates use the map-image coordinate system.

### `navigation_edges`

Represents connections between navigation nodes. Possible fields:
- `edge_id`
- `source_node_id`
- `destination_node_id`
- `distance`
- `is_bidirectional`
- `path_type`

### `location_entrances`

Associates a campus location with one or more navigation nodes. Possible fields:
- `location_id`
- `node_id`
- `entrance_label`
- Optional entrance metadata

These are proposed logical structures, not finalized SQLAlchemy models or migration definitions. Naming and constraints should be aligned with the existing project schema before implementation.

## 7. Application architecture

1. The React frontend presents campus locations as starting-point and destination choices.
2. The frontend sends the selected location IDs to FastAPI.
3. The backend resolves the relevant entrance nodes and runs the routing algorithm over the campus graph.
4. The backend returns ordered route nodes/edges, route distance, turn count and directional instructions.
5. The frontend displays the original campus map and draws the route over it using an SVG layer.
6. The frontend presents step-by-step instructions and a route summary alongside the map.

The browser should not connect directly to MySQL. Navigation data access and route calculation remain behind FastAPI, consistent with the existing application architecture.

## 8. Map rendering

The original RVCE map will be retained as the background image. The frontend will render an SVG overlay aligned to the image.

The overlay can contain:
- A highlighted route polyline following the digitized graph geometry.
- A start marker.
- A destination marker.
- Optional junction markers or direction arrows.
- Optional highlighting of the current instruction segment.

The image and SVG must share the same coordinate transformation. Responsive resizing must preserve alignment; the overlay should scale with the background image rather than use independent screen coordinates.

The map should remain legible while the selected route is visually distinguishable from the original paths.

## 9. Starting-point strategy and future positioning

For the initial version, the student manually selects a known starting building or campus location. This is deterministic and avoids the need for GPS positioning.

Possible future enhancements include:
- QR codes placed at selected buildings or junctions. Scanning a code would identify a known graph node.
- GPS-based approximate outdoor positioning, if suitable coordinates and accuracy are available.
- Bluetooth beacons or Wi-Fi positioning if finer-grained positioning becomes necessary.

These are future options, not dependencies for the initial implementation. Extracting building coordinates from a map service alone would not provide reliable indoor or junction-level positioning.

## 10. Map assumptions and limitations

The supplied map is considered sufficiently accurate to serve as the initial path reference. The paths shown are treated as walkable for this prototype.

Known limitations:
- Stairs and ramps are not explicitly represented.
- Accessibility characteristics are not currently modelled.
- The map may not represent temporary closures or construction.
- Distances derived from image geometry require a scale/calibration step if they are to be displayed in metres.
- Direction classification depends on the accuracy of the digitized path geometry.
- A route can be topologically valid but still require physical verification if the map is ambiguous.

The initial navigator must not claim accessibility-aware routing or precise live positioning.

## 11. Implementation plan

### Stage 1 — Map digitization
- Extract and retain the map image at a known resolution.
- Identify campus locations from the map legend.
- Mark junctions, bends, path endpoints and building entrances.
- Assign stable node identifiers.
- Trace walkable connections and record their geometry.
- Establish a consistent image coordinate system.

### Stage 2 — Graph and data layer
- Finalize navigation entities and relationships.
- Create and seed graph data.
- Associate campus locations with entrance nodes.
- Add approximate edge distances.
- Validate graph connectivity and ensure represented edges correspond to paths on the map.

### Stage 3 — Routing engine
- Implement graph traversal and shortest-path calculation.
- Add turn-aware cost calculation.
- Calibrate the distance/turn trade-off using representative routes.
- Generate directional instructions and turn counts.
- Test known routes, unreachable destinations and multiple possible paths.

### Stage 4 — Frontend integration
- Add starting-location and destination selection.
- Display the original map image.
- Draw the returned route using an aligned SVG overlay.
- Display route instructions, distance (once calibrated) and turn count.
- Handle invalid or unreachable route requests clearly.

### Stage 5 — Validation
- Compare generated routes against paths on the supplied map.
- Walk representative routes on campus and verify the sequence of turns.
- Check routes with multiple junctions and alternative paths.
- Verify that the route overlay aligns at different viewport sizes.
- Record known limitations, particularly stairs, ramps and accessibility.

## 12. Open decisions for implementation

1. Exact graph node placement and naming convention.
2. Whether a location can have multiple entrances and how the preferred entrance is selected.
3. Map image resolution, crop and coordinate calibration.
4. Edge distance estimation and map scale calibration.
5. Turn-angle thresholds and instruction wording.
6. Value and calibration method for the turn penalty.
7. Whether the route response should include full geometry or only ordered node/edge identifiers.
8. Whether navigation data should be editable through an admin interface or maintained through seed/data scripts initially.

## 13. Design summary

The initial Student Navigator will be a **static-start, graph-based campus routing system**:
- Students manually select a starting location and destination.
- A digitized graph represents the walkable campus network.
- A turn-aware route search balances walking distance and number of turns.
- FastAPI performs route calculation using navigation data stored in MySQL.
- React displays the original RVCE map with the calculated path drawn as an SVG overlay.
- GPS and live positioning are deferred.
- Stairs, ramps and accessibility-aware routing are documented limitations.

This approach delivers useful building-to-building navigation without making GPS positioning or a full GIS platform prerequisites for the first implementation.
