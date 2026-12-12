from decimal import Decimal

from sqlalchemy import Engine, text


def book(client, headers, event_id: str, tickets: int = 1):
    response = client.post(
        f"/api/events/{event_id}/book", json={"tickets": tickets}, headers=headers
    )
    assert response.status_code == 201, response.text
    return response.json()


def assert_inventory(database: Engine, event_id: str, *, capacity: int, available: int):
    # Always observe committed final state through an independent connection.
    with database.connect() as connection:
        actual = connection.execute(
            text(
                "SELECT total_capacity, available_seats, "
                "COALESCE((SELECT SUM(tickets) FROM bookings "
                "WHERE event_id = events.id AND status = 'confirmed'), 0) "
                "FROM events WHERE id = :id"
            ),
            {"id": event_id},
        ).one()
        assert tuple(actual) == (capacity, available, capacity - available)
        assert 0 <= actual.available_seats <= actual.total_capacity
        rows = (
            connection.execute(
                text("SELECT * FROM bookings WHERE event_id = :id"), {"id": event_id}
            )
            .mappings()
            .all()
        )
        for row in rows:
            assert row["total_price"] == row["unit_price_snapshot"] * row["tickets"]
            assert row["unit_price_snapshot"] >= Decimal(0)
            assert row["tickets"] > 0
            assert (row["status"] == "cancelled") == (row["cancelled_at"] is not None)
        assert (
            connection.scalar(
                text(
                    "SELECT count(*) FROM bookings b LEFT JOIN events e ON e.id = b.event_id "
                    "LEFT JOIN users u ON u.id = b.user_id WHERE e.id IS NULL OR u.id IS NULL"
                )
            )
            == 0
        )
        return rows
