import heapq
import math


from collections import defaultdict
from itertools import count

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.campus_location import CampusLocation
from app.models.navigation_node import NavigationNode
from app.models.navigation_edge import NavigationEdge
from app.models.location_entrance import LocationEntrance
from app.schemas.navigation import (
    NavigationRouteResponse,
    RouteNodeResponse,
    RouteInstructionResponse,
)

# Tune this after evaluating representative campus routes.
TURN_PENALTY = 40.0

# Ignore small angular deviations caused by map digitization.
TURN_THRESHOLD_DEGREES = 35.0


def get_campus_locations(db: Session):
    return db.scalars(
        select(CampusLocation)
        .where(CampusLocation.is_active.is_(True))
        .order_by(CampusLocation.name)
    ).all()


def load_graph(db: Session):
    nodes = db.scalars(select(NavigationNode)).all()
    edges = db.scalars(select(NavigationEdge)).all()

    node_map = {
        node.node_id: node
        for node in nodes
    }

    adjacency = defaultdict(list)

    for edge in edges:
        if (
            edge.source_node_id not in node_map
            or edge.destination_node_id not in node_map
        ):
            raise ValueError(
                f"Invalid edge reference: "
                f"{edge.source_node_id} -> {edge.destination_node_id}"
            )

        adjacency[edge.source_node_id].append(
            (edge.destination_node_id, edge.distance)
        )

        if edge.is_bidirectional:
            adjacency[edge.destination_node_id].append(
                (edge.source_node_id, edge.distance)
            )

    return node_map, adjacency


def get_location_entrance_nodes(db: Session, location_id: int):
    location = db.get(CampusLocation, location_id)

    if location is None or not location.is_active:
        raise ValueError("Campus location not found.")

    entrance_node_ids = db.scalars(
        select(LocationEntrance.node_id).where(
            LocationEntrance.campus_location_id == location_id
        )
    ).all()

    if not entrance_node_ids:
        raise ValueError(
            f"No navigation entrance configured for {location.name}."
        )

    return location, list(entrance_node_ids)


def calculate_turn(previous_node, current_node, next_node):
    """
    Returns the angle between incoming and outgoing path vectors.
    Coordinates use normalized image space, where y increases downward.
    """

    ax = current_node.x - previous_node.x
    ay = current_node.y - previous_node.y

    bx = next_node.x - current_node.x
    by = next_node.y - current_node.y

    magnitude_a = math.hypot(ax, ay)
    magnitude_b = math.hypot(bx, by)

    if magnitude_a == 0 or magnitude_b == 0:
        return 0.0

    cosine = (
        (ax * bx + ay * by)
        / (magnitude_a * magnitude_b)
    )

    cosine = max(-1.0, min(1.0, cosine))

    return math.degrees(math.acos(cosine))


def is_turn(angle):
    return angle >= TURN_THRESHOLD_DEGREES


def find_best_route(
    node_map,
    adjacency,
    start_nodes,
    destination_nodes,
):
    """
    Turn-aware Dijkstra.

    State = (previous_node_id, current_node_id)

    This is necessary because the cost of reaching a node depends
    on the direction from which the route entered it.
    """

    destination_set = set(destination_nodes)
    counter = count()

    # Heap: (estimated_cost, actual_distance, turn_count, previous, current)
    heap = []

    best_cost = {}
    parent = {}

    for start_node in start_nodes:
        if start_node not in node_map:
            continue

        state = (None, start_node)

        best_cost[state] = 0.0
        parent[state] = None

        heapq.heappush(
            heap,
            (0.0, 0.0, 0, next(counter), None, start_node)
        )

    best_destination_state = None

    while heap:
        cost, distance, turns, _, previous, current = heapq.heappop(heap)

        state = (previous, current)

        if cost > best_cost.get(state, float("inf")):
            continue

        if current in destination_set:
            best_destination_state = state
            break

        for neighbor, edge_distance in adjacency[current]:
            if neighbor == previous:
                continue

            added_turn = 0

            if previous is not None:
                angle = calculate_turn(
                    node_map[previous],
                    node_map[current],
                    node_map[neighbor],
                )

                if is_turn(angle):
                    added_turn = 1

            new_distance = distance + edge_distance
            new_turns = turns + added_turn

            new_cost = (
                new_distance
                + TURN_PENALTY * new_turns
            )

            new_state = (current, neighbor)

            if new_cost < best_cost.get(new_state, float("inf")):
                best_cost[new_state] = new_cost
                parent[new_state] = state

                heapq.heappush(
                    heap,
                    (
                        new_cost,
                        new_distance,
                        new_turns,
                        next(counter),
                        current,
                        neighbor,
                    )
                )

    if best_destination_state is None:
        raise ValueError(
            "No walkable route exists between these locations."
        )

    # Reconstruct route states.
    route_states = []
    state = best_destination_state

    while state is not None:
        route_states.append(state)
        state = parent[state]

    route_states.reverse()

    route_node_ids = [
        current for _, current in route_states
    ]

    # Recalculate final route metrics.
    total_distance = 0.0
    turn_count = 0

    for index in range(len(route_node_ids) - 1):
        current = route_node_ids[index]
        next_node = route_node_ids[index + 1]

        edge_distance = next(
            distance
            for neighbor, distance in adjacency[current]
            if neighbor == next_node
        )

        total_distance += edge_distance

        if index > 0:
            previous = route_node_ids[index - 1]

            angle = calculate_turn(
                node_map[previous],
                node_map[current],
                node_map[next_node],
            )

            if is_turn(angle):
                turn_count += 1

    estimated_cost = total_distance + TURN_PENALTY * turn_count

    return {
        "node_ids": route_node_ids,
        "total_distance": round(total_distance, 2),
        "turn_count": turn_count,
        "estimated_cost": round(estimated_cost, 2),
    }


def get_turn_direction(previous, current, next_node):
    """
    Uses image coordinates: positive y points down.
    """

    ax = current.x - previous.x
    ay = current.y - previous.y

    bx = next_node.x - current.x
    by = next_node.y - current.y

    cross = ax * by - ay * bx

    if abs(cross) < 1e-9:
        return "straight"

    return "right" if cross > 0 else "left"


def generate_instructions(node_map, route_node_ids):
    instructions = []

    if len(route_node_ids) < 2:
        return instructions

    first_node = node_map[route_node_ids[0]]

    instructions.append({
        "step": 1,
        "instruction": f"Start from {first_node.name}.",
        "node_id": first_node.node_id,
    })

    for index in range(1, len(route_node_ids) - 1):
        previous = node_map[route_node_ids[index - 1]]
        current = node_map[route_node_ids[index]]
        next_node = node_map[route_node_ids[index + 1]]

        angle = calculate_turn(previous, current, next_node)

        if not is_turn(angle):
            continue

        direction = get_turn_direction(
            previous,
            current,
            next_node,
        )

        instructions.append({
            "step": len(instructions) + 1,
            "instruction": (
                f"Turn {direction} at {current.name}."
            ),
            "node_id": current.node_id,
        })

    final_node = node_map[route_node_ids[-1]]

    instructions.append({
        "step": len(instructions) + 1,
        "instruction": f"Arrive at {final_node.name}.",
        "node_id": final_node.node_id,
    })

    return instructions


def calculate_route(
    db: Session,
    start_location_id: int,
    destination_location_id: int,
):
    if start_location_id == destination_location_id:
        raise ValueError(
            "Starting location and destination must be different."
        )

    start_location, start_nodes = get_location_entrance_nodes(
        db,
        start_location_id,
    )

    destination, destination_nodes = get_location_entrance_nodes(
        db,
        destination_location_id,
    )

    node_map, adjacency = load_graph(db)

    result = find_best_route(
        node_map,
        adjacency,
        start_nodes,
        destination_nodes,
    )

    route_nodes = [
        node_map[node_id]
        for node_id in result["node_ids"]
    ]

    instructions = generate_instructions(
        node_map,
        result["node_ids"],
    )

    return {
        "start_location": start_location.name,
        "destination": destination.name,
        "nodes": [
            {
                "node_id": node.node_id,
                "name": node.name,
                "x": node.x,
                "y": node.y,
                "node_type": node.node_type,
            }
            for node in route_nodes
        ],
        "instructions": instructions,
        "total_distance": result["total_distance"],
        "turn_count": result["turn_count"],
        "estimated_cost": result["estimated_cost"],
    }
