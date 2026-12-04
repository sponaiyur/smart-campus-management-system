
import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.dependencies import get_current_user
from app.database.base import Base
from app.database.connections import mysql_engine
from app.database.session import get_db
from app.main import app
from app.models.role import Role
from app.models.user import User
from app.models.campus_location import CampusLocation
from app.models.navigation_node import NavigationNode
from app.models.navigation_edge import NavigationEdge
from app.models.location_entrance import LocationEntrance


# --------------------------------------------------
# MYSQL FIXTURES — AUTHENTICATION AND COMPLAINT TESTS
# --------------------------------------------------

@pytest.fixture
def db_connection():
    connection = mysql_engine.connect()
    transaction = connection.begin()

    yield connection

    if transaction.is_active:
        transaction.rollback()

    connection.close()


@pytest.fixture
def db(db_connection):
    session = Session(
        bind=db_connection,
        join_transaction_mode="create_savepoint",
    )

    yield session

    session.close()


@pytest.fixture
def client(db_connection):
    original_overrides = app.dependency_overrides.copy()

    def override_get_db():
        session = Session(
            bind=db_connection,
            join_transaction_mode="create_savepoint",
        )
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(original_overrides)


def login(client, email, password):
    response = client.post(
        "/auth/login",
        json={"email": email, "password": password},
    )

    assert response.status_code == 200, response.text
    return response.json()["access_token"]


@pytest.fixture
def tokens(client):
    return {
        "admin": login(
            client,
            "admin@rvce.edu.in",
            os.getenv("SEED_ADMIN_PASSWORD"),
        ),
        "student": login(
            client,
            "student@rvce.edu.in",
            os.getenv("SEED_STUDENT_PASSWORD"),
        ),
        "staff": login(
            client,
            "staff@rvce.edu.in",
            os.getenv("SEED_STAFF_PASSWORD"),
        ),
    }


@pytest.fixture
def auth_headers(tokens):
    return {
        role: {"Authorization": f"Bearer {token}"}
        for role, token in tokens.items()
    }


# --------------------------------------------------
# SQLITE FIXTURES — NAVIGATION AND TIMETABLE TESTS
# --------------------------------------------------

@pytest.fixture()
def db_session():
    """Isolated in-memory SQLite database; never uses configured MySQL."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    TestingSessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )

    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()

    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def seeded_graph(db_session):
    """Small deterministic graph with two entrances at the start location."""
    start = CampusLocation(
        name="Start Hall",
        description="Test start",
        location_type="BUILDING",
        is_active=True,
    )
    destination = CampusLocation(
        name="Destination Hall",
        description="Test destination",
        location_type="BUILDING",
        is_active=True,
    )
    inactive = CampusLocation(
        name="Inactive Hall",
        description=None,
        location_type="BUILDING",
        is_active=False,
    )

    nodes = [
        NavigationNode(
            node_id="S1", name="Start entrance A",
            x=0.1, y=0.1, node_type="ENTRANCE"
        ),
        NavigationNode(
            node_id="S2", name="Start entrance B",
            x=0.2, y=0.1, node_type="ENTRANCE"
        ),
        NavigationNode(
            node_id="J1", name="Main junction",
            x=0.3, y=0.1, node_type="JUNCTION"
        ),
        NavigationNode(
            node_id="J2", name="Second junction",
            x=0.3, y=0.3, node_type="JUNCTION"
        ),
        NavigationNode(
            node_id="D1", name="Destination entrance",
            x=0.5, y=0.3, node_type="ENTRANCE"
        ),
        NavigationNode(
            node_id="X1", name="Disconnected node",
            x=0.9, y=0.9, node_type="JUNCTION"
        ),
    ]

    db_session.add_all([start, destination, inactive, *nodes])
    db_session.flush()

    edges = [
        NavigationEdge(
            source_node_id="S1",
            destination_node_id="J1",
            distance=10.0,
            is_bidirectional=True,
            path_type="ENTRANCE_ACCESS",
        ),
        NavigationEdge(
            source_node_id="S2",
            destination_node_id="J2",
            distance=4.0,
            is_bidirectional=True,
            path_type="ENTRANCE_ACCESS",
        ),
        NavigationEdge(
            source_node_id="J2",
            destination_node_id="J1",
            distance=4.0,
            is_bidirectional=True,
            path_type="WALKWAY",
        ),
        NavigationEdge(
            source_node_id="J1",
            destination_node_id="D1",
            distance=10.0,
            is_bidirectional=True,
            path_type="ENTRANCE_ACCESS",
        ),
    ]

    db_session.add_all(edges)
    db_session.add_all([
        LocationEntrance(
            campus_location_id=start.campus_location_id,
            node_id="S1",
            entrance_label="A",
        ),
        LocationEntrance(
            campus_location_id=start.campus_location_id,
            node_id="S2",
            entrance_label="B",
        ),
        LocationEntrance(
            campus_location_id=destination.campus_location_id,
            node_id="D1",
        ),
    ])

    db_session.commit()

    return {
        "start": start,
        "destination": destination,
        "inactive": inactive,
        "nodes": {node.node_id: node for node in nodes},
        "edges": edges,
    }


@pytest.fixture()
def student_user(db_session):
    role = Role(role_name="STUDENT")

    user = User(
        email="navigator-student@example.test",
        full_name="Navigator Student",
        password_hash="not-used-by-tests",
        is_active=True,
    )

    user.roles.append(role)
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    return user


@pytest.fixture()
def navigation_client(db_session, student_user):
    original_overrides = app.dependency_overrides.copy()

    def override_get_db():
        yield db_session

    def override_current_user():
        return student_user

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = override_current_user

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(original_overrides)


@pytest.fixture()
def unauthenticated_client(db_session):
    original_overrides = app.dependency_overrides.copy()

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides.pop(get_current_user, None)

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(original_overrides)
