"""Owner enhancement H01, T80-T83: real PostgreSQL seats and legacy booking semantics."""

from uuid import uuid4

import pytest
from booking_helpers import assert_inventory
from event_helpers import create_event
from sqlalchemy import text


def reserved(client, admin, **changes):
    return create_event(
        client,
        admin,
        available_seats=6,
        seating_mode="reserved",
        seating_layout={"rows": 2, "columns": 3},
        **changes,
    )


def seats(client, headers, event_id):
    response = client.get(f"/api/events/{event_id}/seats", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def test_create_numbered_layout_and_legacy_auto_assignment(event_client, database):
    client, admin, customer = event_client
    event = reserved(client, admin)
    assert event["seating_mode"] == "reserved" and event["seat_columns"] == 3
    layout = seats(client, customer, event["id"])
    assert [seat["label"] for seat in layout] == ["A1", "A2", "A3", "B1", "B2", "B3"]
    assert all(seat["available"] for seat in layout)
    assert all(
        set(seat) == {"id", "label", "row_number", "seat_number", "available"} for seat in layout
    )
    response = client.post(f"/api/events/{event['id']}/book", json={"tickets": 2}, headers=customer)
    assert response.status_code == 201, response.text
    booking = response.json()
    assert [seat["label"] for seat in booking["seats"]] == ["A1", "A2"]
    assert booking["total_price"] == "251.00"
    assert_inventory(database, event["id"], capacity=6, available=4)
    assert sum(seat["available"] for seat in seats(client, customer, event["id"])) == 4


def test_explicit_seats_conflict_is_atomic_and_history_survives_rebooking(event_client, database):
    client, admin, customer = event_client
    event = reserved(client, admin)
    layout = seats(client, customer, event["id"])
    path = f"/api/events/{event['id']}/book"
    first = client.post(path, json={"tickets": 1, "seat_ids": [layout[0]["id"]]}, headers=customer)
    assert first.status_code == 201
    refused = client.post(
        path, json={"tickets": 2, "seat_ids": [layout[0]["id"], layout[1]["id"]]}, headers=admin
    )
    assert refused.status_code == 409
    assert refused.json()["error"]["code"] == "SEATS_UNAVAILABLE"
    assert "A1" in refused.json()["error"]["message"]
    assert_inventory(database, event["id"], capacity=6, available=5)
    assert seats(client, customer, event["id"])[1]["available"]
    cancel = f"/api/bookings/{first.json()['id']}/cancel"
    assert client.post(cancel, headers=admin).status_code == 404
    cancelled = client.post(cancel, headers=customer)
    assert cancelled.status_code == 200 and cancelled.json()["seats"] == first.json()["seats"]
    again = client.post(path, json={"tickets": 1, "seat_ids": [layout[0]["id"]]}, headers=admin)
    assert again.status_code == 201
    assert client.post(cancel, headers=customer).status_code == 409
    assert not seats(client, customer, event["id"])[0]["available"]
    assert_inventory(database, event["id"], capacity=6, available=5)
    history = client.get("/api/bookings/me", headers=customer).json()
    assert history[0]["seats"] == first.json()["seats"] and history[0]["status"] == "cancelled"


@pytest.mark.parametrize(
    "selection", [[], None, ["invalid"], [1], "A1", [str(uuid4()), str(uuid4())]]
)
def test_invalid_selection_has_no_inventory_effect(event_client, database, selection):
    client, admin, customer = event_client
    event = reserved(client, admin)
    response = client.post(
        f"/api/events/{event['id']}/book",
        json={"tickets": 1, "seat_ids": selection},
        headers=customer,
    )
    assert response.status_code == 422
    assert_inventory(database, event["id"], capacity=6, available=6)


def test_duplicate_foreign_and_general_admission_selections_rejected(event_client, database):
    client, admin, customer = event_client
    event = reserved(client, admin)
    other = reserved(client, admin, event_code="OTHER")
    seat_id = seats(client, customer, event["id"])[0]["id"]
    foreign_id = seats(client, customer, other["id"])[0]["id"]
    for selected, tickets in [([seat_id, seat_id], 2), ([foreign_id], 1), ([seat_id], 2)]:
        assert (
            client.post(
                f"/api/events/{event['id']}/book",
                json={"tickets": tickets, "seat_ids": selected},
                headers=customer,
            ).status_code
            == 422
        )
    general = create_event(client, admin, event_code="GENERAL")
    assert general["seating_mode"] == "general_admission"
    assert seats(client, customer, general["id"]) == []
    assert (
        client.post(
            f"/api/events/{general['id']}/book",
            json={"tickets": 1, "seat_ids": [seat_id]},
            headers=customer,
        ).status_code
        == 422
    )
    assert_inventory(database, event["id"], capacity=6, available=6)


@pytest.mark.parametrize(
    "changes",
    [
        {"seating_mode": "unknown"},
        {"seating_mode": "reserved"},
        {"seating_layout": {"rows": 2, "columns": 3}},
        {"seating_mode": "reserved", "seating_layout": {"rows": True, "columns": 3}},
        {"seating_mode": "reserved", "seating_layout": {"rows": 2, "columns": "3"}},
        {"seating_mode": "reserved", "seating_layout": {"rows": 0, "columns": 3}},
        {"seating_mode": "reserved", "seating_layout": {"rows": 51, "columns": 3}},
        {"seating_mode": "reserved", "seating_layout": {"rows": 2, "columns": 41}},
        {"seating_mode": "reserved", "seating_layout": {"rows": 2, "columns": 3}},
    ],
)
def test_invalid_layout_rejected_before_persistence(event_client, database, changes):
    from event_helpers import EVENT

    client, admin, _ = event_client
    assert client.post("/api/events", json={**EVENT, **changes}, headers=admin).status_code == 422
    with database.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM events")) == 0


def test_reserved_add_seats_appends_positions_and_preserves_history_rules(event_client, database):
    client, admin, customer = event_client
    event = reserved(client, admin)
    layout = seats(client, customer, event["id"])
    booked = client.post(
        f"/api/events/{event['id']}/book", json={"tickets": 1}, headers=customer
    ).json()
    added = client.post(f"/api/events/{event['id']}/add-seats", json={"seats": 2}, headers=admin)
    assert added.status_code == 200
    after = seats(client, customer, event["id"])
    assert after[:6] == [
        {**seat, "available": False} if index == 0 else seat for index, seat in enumerate(layout)
    ]
    assert [seat["label"] for seat in after[-2:]] == ["C1", "C2"]
    assert (
        client.post(
            f"/api/events/{event['id']}/add-seats", json={"seats": 2000}, headers=admin
        ).status_code
        == 409
    )
    assert (
        client.put(
            f"/api/events/{event['id']}", json={"seating_mode": "general_admission"}, headers=admin
        ).status_code
        == 422
    )
    assert (
        client.put(
            f"/api/events/{event['id']}",
            json={"event_datetime": "2035-01-01T00:00:00Z"},
            headers=admin,
        ).status_code
        == 409
    )
    assert client.delete(f"/api/events/{event['id']}", headers=admin).status_code == 409
    assert client.post(f"/api/bookings/{booked['id']}/cancel", headers=customer).status_code == 200
    assert_inventory(database, event["id"], capacity=8, available=8)
    assert client.delete(f"/api/events/{event['id']}", headers=admin).status_code == 409
    empty = reserved(client, admin, event_code="EMPTY")
    assert client.delete(f"/api/events/{empty['id']}", headers=admin).status_code == 204
    with database.connect() as connection:
        assert (
            connection.scalar(
                text("SELECT count(*) FROM event_seats WHERE event_id = :id"), {"id": empty["id"]}
            )
            == 0
        )


def test_seat_map_authentication_and_missing_event(event_client):
    client, _, customer = event_client
    assert client.get(f"/api/events/{uuid4()}/seats").status_code == 401
    assert client.get(f"/api/events/{uuid4()}/seats", headers=customer).status_code == 404
