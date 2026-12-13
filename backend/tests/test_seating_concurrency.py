"""H01 T84/T85: independent committed PG connections and final individual accounting."""

import pytest
from booking_helpers import api_instances, assert_inventory, ordered_requests, race_requests
from sqlalchemy import event as sql_event
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, OperationalError
from test_reserved_seating import reserved, seats


def accounting(database, event_id, capacity, available):
    records = assert_inventory(database, event_id, capacity=capacity, available=available)
    with database.connect() as connection:
        assert (
            connection.scalar(
                text("SELECT count(*) FROM event_seats WHERE event_id=:id"), {"id": event_id}
            )
            == capacity
        )
        assert (
            connection.scalar(
                text("SELECT count(*) FROM booking_seats WHERE event_id=:id AND active"),
                {"id": event_id},
            )
            == capacity - available
        )
        assert (
            connection.scalar(
                text(
                    "SELECT count(*) FROM (SELECT seat_id FROM booking_seats WHERE active "
                    "GROUP BY seat_id HAVING count(*) > 1) s"
                )
            )
            == 0
        )
        assert (
            connection.scalar(
                text(
                    "SELECT count(*) FROM bookings b WHERE b.event_id=:id AND b.tickets <> "
                    "(SELECT count(*) FROM booking_seats s WHERE s.booking_id=b.id)"
                ),
                {"id": event_id},
            )
            == 0
        )
        assert (
            connection.scalar(
                text(
                    "SELECT count(*) FROM booking_seats s JOIN bookings b ON b.id=s.booking_id "
                    "WHERE s.active <> (b.status='confirmed')"
                )
            )
            == 0
        )
    return records


@pytest.mark.parametrize("overlap", [False, True])
def test_contested_seats_have_one_winner_without_partial_allocation(
    event_client, database, overlap
):
    client, admin, customer = event_client
    original = reserved(client, admin)
    layout = seats(client, customer, original["id"])
    first_ids = [layout[0]["id"], layout[1]["id"]] if overlap else [layout[0]["id"]]
    second_ids = [layout[1]["id"], layout[2]["id"]] if overlap else first_ids
    with api_instances(client) as clients:
        responses = race_requests(
            clients,
            [
                lambda: clients[0].post(
                    f"/api/events/{original['id']}/book",
                    json={"tickets": len(first_ids), "seat_ids": first_ids},
                    headers=customer,
                ),
                lambda: clients[1].post(
                    f"/api/events/{original['id']}/book",
                    json={"tickets": len(second_ids), "seat_ids": second_ids},
                    headers=admin,
                ),
            ],
        )
    assert sorted(response.status_code for response in responses) == [201, 409]
    assert (
        next(response for response in responses if response.status_code == 409).json()["error"][
            "code"
        ]
        == "SEATS_UNAVAILABLE"
    )
    records = accounting(database, original["id"], 6, 6 - len(first_ids))
    assert len(records) == 1


def test_concurrent_duplicate_cancel_and_rebook_keep_old_release_isolated(event_client, database):
    client, admin, customer = event_client
    original = reserved(client, admin)
    layout = seats(client, customer, original["id"])
    payload = {"tickets": 2, "seat_ids": [layout[0]["id"], layout[2]["id"]]}
    booked = client.post(
        f"/api/events/{original['id']}/book", json=payload, headers=customer
    ).json()
    cancel = f"/api/bookings/{booked['id']}/cancel"
    with api_instances(client) as clients:
        responses = race_requests(
            clients,
            [
                lambda: clients[0].post(cancel, headers=customer),
                lambda: clients[1].post(cancel, headers=customer),
            ],
        )
    assert sorted(response.status_code for response in responses) == [200, 409]
    accounting(database, original["id"], 6, 6)
    assert (
        client.post(f"/api/events/{original['id']}/book", json=payload, headers=admin).status_code
        == 201
    )
    assert client.post(cancel, headers=customer).status_code == 409
    accounting(database, original["id"], 6, 4)


@pytest.mark.parametrize("action", ["add-seats", "delete", "reschedule", "price"])
@pytest.mark.parametrize("admin_first", [False, True])
def test_booking_serializes_with_reserved_administration(
    event_client, database, action, admin_first
):
    client, admin, customer = event_client
    original = reserved(client, admin)
    selected = seats(client, customer, original["id"])[0]["id"]
    with api_instances(client) as clients:
        path = f"/api/events/{original['id']}"

        def book():
            return clients[1 if admin_first else 0].post(
                path + "/book", json={"tickets": 1, "seat_ids": [selected]}, headers=customer
            )

        def mutate():
            instance = clients[0 if admin_first else 1]
            if action == "delete":
                return instance.delete(path, headers=admin)
            if action == "add-seats":
                return instance.post(path + "/add-seats", json={"seats": 2}, headers=admin)
            body = (
                {"ticket_price": "9.25"}
                if action == "price"
                else {"event_datetime": "2035-01-01T00:00:00Z"}
            )
            return instance.put(path, json=body, headers=admin)

        responses = ordered_requests(
            database, clients, mutate if admin_first else book, book if admin_first else mutate
        )
    booked, changed = (responses[1], responses[0]) if admin_first else responses
    if action == "delete" and admin_first:
        assert (changed.status_code, booked.status_code) == (204, 404)
        with database.connect() as connection:
            assert (
                connection.scalar(
                    text("SELECT count(*) FROM event_seats WHERE event_id=:id"),
                    {"id": original["id"]},
                )
                == 0
            )
            assert connection.scalar(text("SELECT count(*) FROM booking_seats")) == 0
        return
    assert booked.status_code == 201
    assert changed.status_code == (
        409 if action in {"delete", "reschedule"} and not admin_first else 200
    )
    if action == "price":
        assert booked.json()["unit_price_snapshot"] == ("9.25" if admin_first else "125.50")
    accounting(
        database,
        original["id"],
        8 if action == "add-seats" else 6,
        7 if action == "add-seats" else 5,
    )


@pytest.mark.parametrize("operation", ["book", "cancel"])
def test_failure_after_real_association_write_rolls_back_every_effect(
    event_client, database, operation
):
    client, admin, customer = event_client
    original = reserved(client, admin)
    booking = (
        client.post(
            f"/api/events/{original['id']}/book", json={"tickets": 2}, headers=customer
        ).json()
        if operation == "cancel"
        else None
    )
    observed = []

    def fail(connection, cursor, statement, parameters, context, executemany):
        if (operation == "book" and statement.startswith("INSERT INTO booking_seats")) or (
            operation == "cancel" and statement.startswith("UPDATE booking_seats")
        ):
            observed.append(True)
            raise OperationalError("injected", {}, Exception("test-only failure"))

    engine = client.app.state.database.engine
    sql_event.listen(engine, "after_cursor_execute", fail)
    try:
        response = (
            client.post(f"/api/bookings/{booking['id']}/cancel", headers=customer)
            if booking
            else client.post(
                f"/api/events/{original['id']}/book", json={"tickets": 2}, headers=customer
            )
        )
    finally:
        sql_event.remove(engine, "after_cursor_execute", fail)
    assert observed and response.status_code == 503
    records = accounting(database, original["id"], 6, 4 if booking else 6)
    assert len(records) == (1 if booking else 0)
    if booking:
        assert records[0]["status"] == "confirmed"


def test_database_rejects_duplicate_active_and_cross_event_associations(event_client, database):
    client, admin, customer = event_client
    original = reserved(client, admin)
    first = client.post(
        f"/api/events/{original['id']}/book", json={"tickets": 1}, headers=customer
    ).json()
    second = client.post(
        f"/api/events/{original['id']}/book", json={"tickets": 1}, headers=admin
    ).json()
    other = reserved(client, admin, event_code="OTHER")
    for event_id, seat_id in [
        (original["id"], first["seats"][0]["id"]),
        (other["id"], seats(client, admin, other["id"])[0]["id"]),
    ]:
        with pytest.raises(IntegrityError), database.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO booking_seats "
                    "(booking_id, seat_id, event_id, label, position, active) "
                    "VALUES (:booking,:seat,:event,'A1',1,true)"
                ),
                {"booking": second["id"], "seat": seat_id, "event": event_id},
            )
    with pytest.raises(IntegrityError), database.begin() as connection:
        connection.execute(
            text("UPDATE events SET seat_columns=NULL WHERE id=:id"), {"id": original["id"]}
        )
    accounting(database, original["id"], 6, 4)


def test_numbering_continues_after_z_without_relabelling(event_client, database):
    client, admin, customer = event_client
    original = create_numbered_rows(client, admin)
    layout = seats(client, customer, original["id"])
    assert [seat["label"] for seat in layout[-3:]] == ["Y1", "Z1", "AA1"]
    accounting(database, original["id"], 27, 27)


def create_numbered_rows(client, admin):
    from event_helpers import create_event

    return create_event(
        client,
        admin,
        available_seats=27,
        seating_mode="reserved",
        seating_layout={"rows": 27, "columns": 1},
    )


@pytest.mark.parametrize("cancel_first", [False, True])
def test_booking_vs_cancellation_of_the_same_seat_has_serial_outcome(
    event_client, database, cancel_first
):
    client, admin, customer = event_client
    original = reserved(client, admin)
    selected = seats(client, customer, original["id"])[0]["id"]
    payload = {"tickets": 1, "seat_ids": [selected]}
    old = client.post(f"/api/events/{original['id']}/book", json=payload, headers=customer).json()
    with api_instances(client) as clients:

        def cancel():
            return clients[0 if cancel_first else 1].post(
                f"/api/bookings/{old['id']}/cancel", headers=customer
            )

        def book():
            return clients[1 if cancel_first else 0].post(
                f"/api/events/{original['id']}/book", json=payload, headers=admin
            )

        results = ordered_requests(
            database, clients, cancel if cancel_first else book, book if cancel_first else cancel
        )
    assert [response.status_code for response in results] == (
        [200, 201] if cancel_first else [409, 200]
    )
    accounting(database, original["id"], 6, 5 if cancel_first else 6)


@pytest.mark.parametrize("operation", ["book", "cancel"])
def test_reserved_start_and_lock_timeout_never_change_allocations(
    event_client, database, operation
):
    from concurrent.futures import ThreadPoolExecutor
    from datetime import timedelta
    from threading import Event as Signal

    from event_helpers import NOW

    client, admin, customer = event_client
    original = reserved(client, admin)
    old = (
        client.post(
            f"/api/events/{original['id']}/book", json={"tickets": 1}, headers=customer
        ).json()
        if operation == "cancel"
        else None
    )
    path = f"/api/bookings/{old['id']}/cancel" if old else f"/api/events/{original['id']}/book"
    body = {} if old else {"json": {"tickets": 1}}
    with database.begin() as holder:
        holder.execute(
            text("SELECT id FROM events WHERE id=:id FOR UPDATE"), {"id": original["id"]}
        )
        response = client.post(path, headers=customer, **body)
    assert response.status_code == 503
    accounting(database, original["id"], 6, 5 if old else 6)
    attempted = Signal()
    current = [NOW]
    client.app.state.clock = lambda session: current[0]

    def observe(connection, cursor, statement, parameters, context, executemany):
        if "FOR UPDATE" in statement and "FROM events" in statement:
            attempted.set()

    engine = client.app.state.database.engine
    sql_event.listen(engine, "before_cursor_execute", observe)
    try:
        with ThreadPoolExecutor(max_workers=1) as pool:
            with database.begin() as holder:
                holder.execute(
                    text("SELECT id FROM events WHERE id=:id FOR UPDATE"), {"id": original["id"]}
                )
                future = pool.submit(client.post, path, headers=customer, **body)
                assert attempted.wait(timeout=5)
                current[0] = NOW + timedelta(days=3)
            result = future.result(timeout=10)
    finally:
        sql_event.remove(engine, "before_cursor_execute", observe)
    assert result.status_code == 409 and result.json()["error"]["code"] == "EVENT_STARTED"
    accounting(database, original["id"], 6, 5 if old else 6)
