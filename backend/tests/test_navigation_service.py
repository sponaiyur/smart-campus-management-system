import pytest
from app.services.navigation import (
    calculate_route, get_campus_locations, get_location_entrance_nodes,
)
from app.models.campus_location import CampusLocation
from app.models.location_entrance import LocationEntrance


def test_get_campus_locations_returns_only_active_locations_sorted(db_session, seeded_graph):
    locations = get_campus_locations(db_session)
    assert [x.name for x in locations] == ["Destination Hall", "Start Hall"]


def test_get_location_entrance_nodes_returns_all_mappings(db_session, seeded_graph):
    location, node_ids = get_location_entrance_nodes(
        db_session, seeded_graph["start"].campus_location_id)
    assert location.name == "Start Hall"
    assert set(node_ids) == {"S1", "S2"}


def test_get_location_entrance_nodes_rejects_missing_location(db_session):
    with pytest.raises(ValueError, match="Campus location not found"):
        get_location_entrance_nodes(db_session, 99999)


def test_get_location_entrance_nodes_rejects_inactive_location(db_session, seeded_graph):
    with pytest.raises(ValueError, match="Campus location not found"):
        get_location_entrance_nodes(
            db_session, seeded_graph["inactive"].campus_location_id)


def test_get_location_entrance_nodes_rejects_location_without_entrance(db_session, seeded_graph):
    orphan = CampusLocation(name="Orphan Hall", location_type="BUILDING", is_active=True)
    db_session.add(orphan)
    db_session.commit()
    with pytest.raises(ValueError, match="No navigation entrance configured"):
        get_location_entrance_nodes(db_session, orphan.campus_location_id)


def test_calculate_route_returns_expected_structure(db_session, seeded_graph):
    result = calculate_route(
        db_session,
        seeded_graph["start"].campus_location_id,
        seeded_graph["destination"].campus_location_id,
    )
    assert result["start_location"] == "Start Hall"
    assert result["destination"] == "Destination Hall"
    assert result["nodes"][0]["node_id"] in {"S1", "S2"}
    assert result["nodes"][-1]["node_id"] == "D1"
    assert result["total_distance"] > 0
    assert result["estimated_cost"] >= result["total_distance"]
    assert result["instructions"][0]["instruction"].startswith("Start from")
    assert result["instructions"][-1]["instruction"].startswith("Arrive at")


def test_calculate_route_rejects_same_location(db_session, seeded_graph):
    location_id = seeded_graph["start"].campus_location_id
    with pytest.raises(ValueError, match="must be different"):
        calculate_route(db_session, location_id, location_id)


def test_calculate_route_rejects_disconnected_destination(db_session, seeded_graph):
    disconnected = CampusLocation(
        name="Disconnected Hall", location_type="BUILDING", is_active=True)
    db_session.add(disconnected)
    db_session.flush()
    db_session.add(LocationEntrance(
        campus_location_id=disconnected.campus_location_id, node_id="X1"))
    db_session.commit()
    with pytest.raises(ValueError, match="No walkable route"):
        calculate_route(
            db_session,
            seeded_graph["start"].campus_location_id,
            disconnected.campus_location_id,
        )
