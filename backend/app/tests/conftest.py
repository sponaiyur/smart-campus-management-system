
import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.database.connections import mysql_engine
from app.database.session import get_db
from app.main import app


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

    with TestClient(app) as test_client:
        yield test_client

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
