"""API-level tests for the new domain modules."""

from collections.abc import Iterator
import sqlite3

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.core.enums import Role
from app.core.security import create_access_token, hash_password
from app.main import app
from app.modules.auth.models import User


@pytest.fixture
def client() -> Iterator[TestClient]:
    """Provide an isolated SQLite database for each API test."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection: sqlite3.Connection, _: object) -> None:
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    with Session(engine) as db:
        db.add(
            User(
                email="manager@example.test",
                hashed_password=hash_password("ManagerPass123!"),
                role=Role.GESTIONNAIRE,
            )
        )
        db.commit()

    def override_get_db() -> Iterator[Session]:
        with Session(engine) as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    app.state.test_engine = engine
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    del app.state.test_engine
    Base.metadata.drop_all(engine)
    engine.dispose()


def _login(client: TestClient, email: str, password: str) -> dict[str, str]:
    response = client.post("/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def _create_courier_account(
    client: TestClient, email: str, password: str, courier_id: int
) -> dict[str, str]:
    with Session(client.app.state.test_engine) as db:
        db.add(
            User(
                email=email,
                hashed_password=hash_password(password),
                role=Role.LIVREUR,
                courier_id=courier_id,
            )
        )
        db.commit()
    return _login(client, email, password)


def test_domain_crud_and_parcel_delivery_lifecycle(client: TestClient) -> None:
    """Exercise CRUD, ownership, filters, status rules, and delivery history."""
    manager = _login(client, "manager@example.test", "ManagerPass123!")
    assert client.get("/zones/").status_code == 401
    assert client.get("/zones/", headers={"X-Role": "manager"}).status_code == 401

    zone_response = client.post(
        "/zones/",
        headers=manager,
        json={"name": "North", "postal_code": "10000"},
    )
    assert zone_response.status_code == 201
    zone_id = zone_response.json()["id"]
    other_zone_response = client.post(
        "/zones/",
        headers=manager,
        json={"name": "South", "postal_code": "20000"},
    )
    other_zone_id = other_zone_response.json()["id"]

    courier_response = client.post(
        "/couriers",
        headers=manager,
        json={
            "first_name": "Amina",
            "last_name": "Courier",
            "phone": "0600000001",
            "vehicle": "Van",
            "zone_id": zone_id,
        },
    )
    assert courier_response.status_code == 201
    courier_id = courier_response.json()["id"]
    assert client.get("/couriers?page=1&size=1&sort_by=last_name", headers=manager).json()[
        "total"
    ] == 1
    courier_auth = _create_courier_account(
        client, "courier@example.test", "CourierPass123!", courier_id
    )
    assert client.get(f"/couriers/{courier_id}", headers=courier_auth).status_code == 200
    assert (
        client.get(
            f"/couriers/{courier_id + 100}", headers=courier_auth
        )
        .status_code
        == 404
    )
    assert (
        client.put(
            f"/couriers/{courier_id}",
            headers=manager,
            json={"vehicle": "Electric van"},
        ).json()["vehicle"]
        == "Electric van"
    )

    other_courier_response = client.post(
        "/couriers",
        headers=manager,
        json={
            "first_name": "Yassir",
            "last_name": "Driver",
            "phone": "0600000002",
            "vehicle": "Bike",
            "zone_id": other_zone_id,
        },
    )
    other_courier_id = other_courier_response.json()["id"]
    assert (
        client.get(f"/couriers/{other_courier_id}", headers=courier_auth).status_code
        == 403
    )
    courier_search = client.get(
        "/couriers?q=0600000002&zone_id="
        f"{other_zone_id}&page=1&size=10&sort_by=phone&order=desc",
        headers=manager,
    )
    assert courier_search.json()["total"] == 1
    assert courier_search.json()["items"][0]["id"] == other_courier_id

    client_response = client.post(
        "/clients",
        headers=manager,
        json={
            "first_name": "Sara",
            "last_name": "Client",
            "email": "sara@example.test",
            "phone": "0600000003",
            "address": "1 Main Street",
        },
    )
    assert client_response.status_code == 201
    client_id = client_response.json()["id"]
    registration = client.post(
        "/auth/register",
        json={
            "email": "sara@example.test",
            "password": "ClientPass123!",
            "first_name": "Sara",
            "last_name": "Client",
            "phone": "0600000003",
            "address": "1 Main Street",
        },
    )
    assert registration.status_code == 201
    assert client.post(
        "/auth/register",
        json={
            "email": "sara@example.test",
            "password": "AnotherPass123!",
            "first_name": "Sara",
            "last_name": "Duplicate",
            "phone": "0600000003",
            "address": "Other Street",
        },
    ).status_code == 409
    assert client.post(
        "/auth/login",
        json={"email": "sara@example.test", "password": "WrongPass123!"},
    ).status_code == 401
    client_auth = _login(client, "sara@example.test", "ClientPass123!")
    me = client.get("/auth/me", headers=client_auth)
    assert me.json()["role"] == "CLIENT_EXPEDITEUR"
    assert client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {create_access_token(me.json()['id'], 'CLIENT_EXPEDITEUR', -1)}"},
    ).status_code == 401
    assert client.get(
        "/auth/me", headers={"Authorization": "Bearer tampered.token.value"}
    ).status_code == 401
    assert client.get("/zones/", headers=client_auth).status_code == 403
    assert client.get(
        f"/clients/{client_id}", headers=client_auth
    ).status_code == 200
    assert client.get(
        "/clients?q=sara&page=1&size=10&sort_by=email", headers=manager
    ).json()["total"] == 1
    assert client.put(
        f"/clients/{client_id}",
        headers=manager,
        json={"address": "2 Main Street"},
    ).json()["address"] == "2 Main Street"
    assert client.post(
        "/clients",
        headers=manager,
        json={
            "first_name": "Duplicate",
            "last_name": "Email",
            "email": "sara@example.test",
            "phone": "0600000004",
            "address": "Other Street",
        },
    ).status_code == 409

    recipient_response = client.post(
        "/recipients",
        headers=manager,
        json={
            "first_name": "Nora",
            "last_name": "Recipient",
            "email": "nora@example.test",
            "phone": "0600000005",
            "address": "3 Main Street",
        },
    )
    assert recipient_response.status_code == 201
    recipient_id = recipient_response.json()["id"]
    assert client.get(
        f"/recipients/{recipient_id}", headers=manager
    ).status_code == 200
    assert client.get(
        "/recipients?q=nora&page=1&size=10&sort_by=last_name", headers=manager
    ).json()["total"] == 1
    assert client.put(
        f"/recipients/{recipient_id}",
        headers=manager,
        json={"address": "4 Main Street"},
    ).json()["address"] == "4 Main Street"

    mismatch_create = client.post(
        "/parcels",
        headers=client_auth,
        json={
            "description": "Zone mismatch",
            "weight": 2.5,
            "destination_city": "Rabat",
            "courier_id": other_courier_id,
            "recipient_id": recipient_id,
            "zone_id": zone_id,
        },
    )
    assert mismatch_create.status_code == 422
    assert mismatch_create.json()["message"] == (
        "Le livreur doit appartenir à la même zone que le colis."
    )

    parcel_response = client.post(
        "/parcels",
        headers=client_auth,
        json={
            "description": "Books",
            "weight": 2.5,
            "destination_city": "Rabat",
            "recipient_id": recipient_id,
            "zone_id": zone_id,
        },
    )
    assert parcel_response.status_code == 201
    parcel = parcel_response.json()
    parcel_id = parcel["id"]
    assert parcel["tracking_number"].startswith("SDMS-")
    assert parcel["status"] == "CREATED"

    history_path = f"/parcels/{parcel_id}/history"
    assert client.get(history_path, headers=client_auth).json()[0]["status"] == "CREATED"
    assert client.get(
        f"/parcels/{parcel_id}", headers=client_auth
    ).status_code == 200
    assert client.get(f"/parcels/{parcel_id}").status_code == 401
    assert client.get(f"/parcels/track/{parcel['tracking_number']}").status_code == 200
    public_status = client.get(f"/public/colis/{parcel_id}/statut")
    assert public_status.status_code == 200
    assert set(public_status.json()) == {"status", "last_update", "destination_city"}
    assert client.get(f"/public/colis/{parcel_id + 999}/statut").status_code == 404
    assert client.get(
        "/parcels?page=1&size=10&status=CREATED&zone_id="
        f"{zone_id}&destination_city=Rabat&priority=MEDIUM&q=Books",
        headers=manager,
    ).json()["total"] == 1
    assert client.get(f"/parcels/track/{parcel['tracking_number']}").status_code == 200
    assert client.put(
        f"/parcels/{parcel_id}",
        headers=manager,
        json={"description": "Books and documents"},
    ).json()["description"] == "Books and documents"

    assert client.patch(
        f"/parcels/{parcel_id}/assign",
        headers=manager,
        json={"courier_id": other_courier_id},
    ).status_code == 422
    assert client.patch(
        f"/parcels/{parcel_id}/assign",
        headers=manager,
        json={"courier_id": courier_id},
    ).status_code == 200
    assert client.get(
        "/parcels/my?page=1&size=10", headers=courier_auth
    ).json()["total"] == 1

    invalid_transition = client.patch(
        f"/parcels/{parcel_id}/status",
        headers=manager,
        json={"status": "STORED"},
    )
    assert invalid_transition.status_code == 422

    assert client.patch(
        f"/parcels/{parcel_id}/status",
        headers=_create_courier_account(
            client, "other-courier@example.test", "CourierPass456!", other_courier_id
        ),
        json={"status": "COLLECTED"},
    ).status_code == 403
    assert client.patch(
        f"/parcels/{parcel_id}/status",
        headers=courier_auth,
        json={"status": "COLLECTED", "comment": "Collected"},
    ).status_code == 200
    assert client.patch(
        f"/parcels/{parcel_id}/status",
        headers=manager,
        json={"status": "IN_TRANSIT"},
    ).status_code == 200
    assert client.patch(
        f"/parcels/{parcel_id}/status",
        headers=manager,
        json={"status": "OUT_FOR_DELIVERY"},
    ).status_code == 200
    missing_proof = client.patch(
        f"/parcels/{parcel_id}/status",
        headers=manager,
        json={"status": "DELIVERED"},
    )
    assert missing_proof.status_code == 422
    assert missing_proof.json()["message"] == (
        "Preuve de livraison obligatoire pour un colis livré."
    )
    delivered = client.patch(
        f"/parcels/{parcel_id}/status",
        headers=manager,
        json={"status": "DELIVERED", "delivery_proof_path": "proofs/signature.png"},
    )
    assert delivered.status_code == 200
    assert delivered.json()["status"] == "DELIVERED"
    assert [entry["status"] for entry in client.get(history_path, headers=manager).json()] == [
        "CREATED",
        "COLLECTED",
        "IN_TRANSIT",
        "OUT_FOR_DELIVERY",
        "DELIVERED",
    ]

    assert client.delete(f"/parcels/{parcel_id}", headers=manager).status_code == 204
    assert client.delete(f"/couriers/{courier_id}", headers=manager).status_code == 204
    assert client.delete(f"/couriers/{other_courier_id}", headers=manager).status_code == 204
    assert client.delete(f"/clients/{client_id}", headers=manager).status_code == 204
    assert client.delete(f"/recipients/{recipient_id}", headers=manager).status_code == 204
    assert client.get("/docs").status_code == 200
    openapi = client.get("/openapi.json").json()
    assert "/parcels/{parcel_id}/history" in openapi["paths"]
