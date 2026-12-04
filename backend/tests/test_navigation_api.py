
def test_list_locations_returns_active_locations(
    navigation_client, seeded_graph
):
    response = navigation_client.get("/navigation/locations")
    assert response.status_code == 200
    assert [x["name"] for x in response.json()] == [
        "Destination Hall",
        "Start Hall",
    ]


def test_list_locations_requires_authentication(unauthenticated_client):
    response = unauthenticated_client.get("/navigation/locations")
    assert response.status_code == 401


def test_post_route_returns_route_payload(
    navigation_client, seeded_graph
):
    response = navigation_client.post(
        "/navigation/route",
        json={
            "start_location_id": seeded_graph["start"].campus_location_id,
            "destination_location_id": (
                seeded_graph["destination"].campus_location_id
            ),
        },
    )

    assert response.status_code == 200

    data = response.json()
    assert data["start_location"] == "Start Hall"
    assert data["destination"] == "Destination Hall"
    assert len(data["nodes"]) >= 2
    assert data["nodes"][0]["node_id"] in {"S1", "S2"}
    assert data["nodes"][-1]["node_id"] == "D1"
    assert data["instructions"][0]["step"] == 1
    assert data["total_distance"] > 0


def test_post_route_requires_authentication(unauthenticated_client):
    response = unauthenticated_client.post(
        "/navigation/route",
        json={
            "start_location_id": 1,
            "destination_location_id": 2,
        },
    )
    assert response.status_code == 401


def test_post_route_rejects_same_location(
    navigation_client, seeded_graph
):
    location_id = seeded_graph["start"].campus_location_id

    response = navigation_client.post(
        "/navigation/route",
        json={
            "start_location_id": location_id,
            "destination_location_id": location_id,
        },
    )

    assert response.status_code == 400
    assert "must be different" in response.json()["detail"]


def test_post_route_rejects_invalid_location(navigation_client):
    response = navigation_client.post(
        "/navigation/route",
        json={
            "start_location_id": 999,
            "destination_location_id": 1000,
        },
    )

    assert response.status_code == 400
    assert "not found" in response.json()["detail"].lower()


def test_post_route_validates_request_schema(navigation_client):
    missing = navigation_client.post(
        "/navigation/route",
        json={"start_location_id": 1},
    )

    zero = navigation_client.post(
        "/navigation/route",
        json={
            "start_location_id": 0,
            "destination_location_id": 2,
        },
    )

    assert missing.status_code == 422
    assert zero.status_code == 422


def test_post_route_reports_unreachable_destination(
    navigation_client, db_session, seeded_graph
):
    from app.models.campus_location import CampusLocation
    from app.models.location_entrance import LocationEntrance

    disconnected = CampusLocation(
        name="Disconnected Hall",
        location_type="BUILDING",
        is_active=True,
    )

    db_session.add(disconnected)
    db_session.flush()

    db_session.add(
        LocationEntrance(
            campus_location_id=disconnected.campus_location_id,
            node_id="X1",
        )
    )
    db_session.commit()

    response = navigation_client.post(
        "/navigation/route",
        json={
            "start_location_id": seeded_graph["start"].campus_location_id,
            "destination_location_id": (
                disconnected.campus_location_id
            ),
        },
    )

    assert response.status_code == 400
    assert "No walkable route" in response.json()["detail"]
