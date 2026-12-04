import pytest
from app.services.navigation import (
    calculate_turn, find_best_route, generate_instructions,
    get_turn_direction, is_turn, load_graph, TURN_THRESHOLD_DEGREES,
)
from app.models.navigation_node import NavigationNode
from app.models.navigation_edge import NavigationEdge


def test_load_graph_adds_reverse_for_bidirectional_edges(db_session, seeded_graph):
    node_map, adjacency = load_graph(db_session)
    assert "J1" in node_map
    assert ("S1", 10.0) in adjacency["J1"]
    assert ("J1", 10.0) in adjacency["S1"]


def test_load_graph_does_not_add_reverse_for_one_way_edge(db_session, seeded_graph):
    db_session.add(NavigationEdge(
        source_node_id="J1", destination_node_id="X1", distance=7.0,
        is_bidirectional=False, path_type="ONE_WAY"))
    db_session.commit()
    _, adjacency = load_graph(db_session)
    assert ("X1", 7.0) in adjacency["J1"]
    assert ("J1", 7.0) not in adjacency["X1"]


def test_load_graph_rejects_invalid_edge_reference(db_session, seeded_graph):
    db_session.add(NavigationEdge(
        source_node_id="J1", destination_node_id="MISSING", distance=1.0,
        is_bidirectional=True, path_type="WALKWAY"))
    db_session.commit()
    with pytest.raises(ValueError, match="Invalid edge reference"):
        load_graph(db_session)


def test_calculate_turn_detects_right_angle(seeded_graph):
    n = seeded_graph["nodes"]
    angle = calculate_turn(n["S1"], n["J1"], n["J2"])
    assert angle == pytest.approx(90.0)
    assert is_turn(angle)


def test_calculate_turn_is_zero_for_straight_path():
    a = NavigationNode(node_id="A", name="A", x=0.0, y=0.0, node_type="JUNCTION")
    b = NavigationNode(node_id="B", name="B", x=1.0, y=0.0, node_type="JUNCTION")
    c = NavigationNode(node_id="C", name="C", x=2.0, y=0.0, node_type="JUNCTION")
    assert calculate_turn(a, b, c) == pytest.approx(0.0)
    assert not is_turn(0.0)


def test_get_turn_direction_uses_image_coordinate_convention():
    a = NavigationNode(node_id="A", name="A", x=0.0, y=0.0, node_type="JUNCTION")
    b = NavigationNode(node_id="B", name="B", x=1.0, y=0.0, node_type="JUNCTION")
    right = NavigationNode(node_id="C", name="C", x=1.0, y=1.0, node_type="JUNCTION")
    left = NavigationNode(node_id="D", name="D", x=1.0, y=-1.0, node_type="JUNCTION")
    assert get_turn_direction(a, b, right) == "right"
    assert get_turn_direction(a, b, left) == "left"


def test_find_best_route_selects_lowest_cost_with_multiple_start_entrances(seeded_graph):
    nodes = seeded_graph["nodes"]

    # Geometry makes the S1 path incur a turn, while the S2 path is straight.
    # This ensures the lower turn-aware cost is genuinely the S2 route.
    nodes["S1"].x, nodes["S1"].y = 1.0, 1.0
    nodes["S2"].x, nodes["S2"].y = 0.0, 0.0
    nodes["J2"].x, nodes["J2"].y = 1.0, 0.0
    nodes["J1"].x, nodes["J1"].y = 2.0, 0.0
    nodes["D1"].x, nodes["D1"].y = 3.0, 0.0

    adjacency = {
        "S1": [("J1", 10.0)], "S2": [("J2", 4.0)],
        "J2": [("J1", 4.0)], "J1": [("D1", 10.0)],
        "D1": [], "X1": [],
    }
    result = find_best_route(nodes, adjacency, ["S1", "S2"], ["D1"])
    assert result["node_ids"] == ["S2", "J2", "J1", "D1"]
    assert result["total_distance"] == pytest.approx(18.0)


def test_find_best_route_supports_multiple_destination_entrances(seeded_graph):
    nodes = seeded_graph["nodes"]
    adjacency = {
        "S1": [("J1", 10.0)], "S2": [("J2", 4.0)],
        "J2": [("J1", 4.0)], "J1": [("D1", 10.0)],
        "D1": [], "X1": [],
    }
    result = find_best_route(nodes, adjacency, ["S2"], ["D1", "X1"])
    assert result["node_ids"][-1] == "D1"


def test_find_best_route_raises_when_destination_unreachable(seeded_graph):
    with pytest.raises(ValueError, match="No walkable route"):
        find_best_route(
            seeded_graph["nodes"],
            {key: [] for key in seeded_graph["nodes"]},
            ["S1"], ["D1"],
        )


def test_generate_instructions_includes_start_turn_and_arrival():
    nodes = {
        "A": NavigationNode(node_id="A", name="Entrance", x=0.0, y=0.0, node_type="ENTRANCE"),
        "B": NavigationNode(node_id="B", name="Junction", x=1.0, y=0.0, node_type="JUNCTION"),
        "C": NavigationNode(node_id="C", name="Destination", x=1.0, y=1.0, node_type="ENTRANCE"),
    }
    result = generate_instructions(nodes, ["A", "B", "C"])
    assert result[0]["instruction"] == "Start from Entrance."
    assert result[-1]["instruction"] == "Arrive at Destination."
    assert any("Turn right" in item["instruction"] for item in result)
