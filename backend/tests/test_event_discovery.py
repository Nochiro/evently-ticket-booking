"""R03/R05 T07/T10-T14: real catalogue/detail/search and UTC/IST bounds."""

from datetime import datetime
from uuid import UUID, uuid4

import pytest
from event_helpers import create_event
from sqlalchemy import Engine, text


@pytest.fixture
def catalogue(event_client, database: Engine):
    client, admin, customer = event_client
    definitions = [
        dict(
            event_code="A",
            name="Jazz %_\\' Night",
            venue="Paper 100%_\\ Hall",
            category="Music",
            event_datetime="2030-01-01T18:30:00Z",
            ticket_price="0",
            available_seats=0,
        ),
        dict(
            event_code="B",
            name="Jazz Evening",
            venue="Paper Hall",
            category="Music",
            event_datetime="2030-01-02T18:29:59.999999Z",
            ticket_price="10.10",
        ),
        dict(
            event_code="C",
            name="Jazz After",
            venue="Glass Room",
            category="Music Theory",
            event_datetime="2030-01-02T18:30:00Z",
            ticket_price="20",
        ),
        dict(
            event_code="D",
            name="Comedy",
            venue="Paper Hall",
            category="Comedy",
            event_datetime="2030-01-03T12:00:00Z",
            ticket_price="10.10",
        ),
        dict(
            event_code="E",
            name="Forum",
            venue="Glass Room",
            category="Talk",
            event_datetime="2030-01-01T18:30:00Z",
            ticket_price="5",
        ),
        dict(event_code="PAST", name="Jazz Archive", category="Music"),
    ]
    records = [create_event(client, admin, **definition) for definition in definitions]
    with database.begin() as connection:
        connection.execute(
            text(
                "UPDATE events SET event_datetime = '2030-01-01T00:00:00Z' "
                "WHERE event_code = 'PAST'"
            )
        )
    return client, admin, customer, records


def codes(response):
    assert response.status_code == 200, response.text
    return {item["event_code"] for item in response.json()}


def test_upcoming_catalogue_includes_sold_out_and_stably_orders(catalogue):
    client, _, customer, records = catalogue
    response = client.get("/api/events", headers=customer)
    assert codes(response) == {"A", "B", "C", "D", "E"}
    expected = sorted(
        records[:5],
        key=lambda item: (datetime.fromisoformat(item["event_datetime"]), UUID(item["id"])),
    )
    assert [item["id"] for item in response.json()] == [item["id"] for item in expected]
    assert (
        next(item for item in response.json() if item["event_code"] == "A")["available_seats"] == 0
    )


def test_empty_catalogue_and_search_are_arrays(event_client):
    client, _, customer = event_client
    for path in ["/api/events", "/api/events/search"]:
        response = client.get(path, headers=customer)
        assert response.status_code == 200
        assert response.json() == []


def test_all_scope_and_past_detail(catalogue):
    client, admin, customer, records = catalogue
    assert codes(client.get("/api/events?scope=all", headers=admin)) == {
        "A",
        "B",
        "C",
        "D",
        "E",
        "PAST",
    }
    assert client.get("/api/events?scope=all", headers=customer).status_code == 403
    assert client.get("/api/events?scope=invalid", headers=admin).status_code == 422
    response = client.get("/api/events/" + records[-1]["id"], headers=customer)
    assert response.status_code == 200
    assert response.json()["event_datetime"] == "2030-01-01T00:00:00Z"


@pytest.mark.parametrize(
    "method,path,body",
    [
        ("GET", "/api/events", None),
        ("GET", "/api/events/search", None),
        ("GET", "/api/events/invalid", None),
        ("POST", "/api/events", {}),
    ],
)
def test_every_event_route_requires_authentication(event_client, method, path, body):
    client, _, _ = event_client
    response = client.request(method, path, json=body)
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize(
    "params,expected",
    [
        ({"name": " jazz "}, {"A", "B", "C"}),
        ({"venue": "paper"}, {"A", "B", "D"}),
        ({"category": " music "}, {"A", "B"}),
        ({"name": "%"}, {"A"}),
        ({"name": "_"}, {"A"}),
        ({"name": "\\"}, {"A"}),
        ({"name": "'"}, {"A"}),
        ({"venue": "100%_\\"}, {"A"}),
        ({"name": "%' OR 1=1 --"}, set()),
        ({"category": "Music%"}, set()),
        ({"date_from": "2030-01-02", "date_to": "2030-01-02"}, {"A", "B", "E"}),
        ({"date_to": "2030-01-01"}, set()),
        ({"date_from": "2030-01-03"}, {"C", "D"}),
        (
            {"date_from": "2030-01-02T18:29:59.999999Z", "date_to": "2030-01-02T18:29:59.999999Z"},
            {"B"},
        ),
        ({"date_from": "2030-01-02T00:00:00+05:30", "date_to": "2030-01-01T18:30:00Z"}, {"A", "E"}),
        ({"price_min": "10.10", "price_max": "10.10"}, {"B", "D"}),
        ({"price_max": "0"}, {"A"}),
        ({"price_min": "20"}, {"C"}),
        (
            {
                "name": "jazz",
                "venue": "paper",
                "category": "music",
                "price_min": "10.10",
                "date_from": "2030-01-02",
                "date_to": "2030-01-02",
            },
            {"B"},
        ),
    ],
)
def test_search_filters_are_literal_and_combined(catalogue, params, expected):
    client, _, customer, _ = catalogue
    assert codes(client.get("/api/events/search", params=params, headers=customer)) == expected


def test_search_and_catalogue_use_same_order(catalogue):
    client, _, customer, _ = catalogue
    assert (
        client.get("/api/events/search", headers=customer).json()
        == client.get("/api/events", headers=customer).json()
    )


@pytest.mark.parametrize(
    "params",
    [
        {"name": " "},
        {"name": "x" * 161},
        {"venue": "x" * 201},
        {"category": "x" * 61},
        {"date_from": "bad"},
        {"date_to": "2030-02-30"},
        {"date_from": "2030-01-02T12:00:00"},
        {"date_from": ""},
        {"date_to": "9999-12-31"},
        {"price_min": "-1"},
        {"price_max": "1.001"},
        {"price_min": "NaN"},
        {"price_max": "Infinity"},
        {"price_min": "1e2"},
        {"price_max": "100000000"},
        {"unknown": "typo"},
        {"scope": "all"},
        [("name", "Jazz"), ("name", "Comedy")],
        [("price_min", "0"), ("price_min", "5")],
    ],
)
def test_invalid_search_parameters_are_rejected(event_client, params):
    client, _, customer = event_client
    response = client.get("/api/events/search", params=params, headers=customer)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.parametrize(
    "params",
    [
        {"price_min": "2", "price_max": "1"},
        {"date_from": "2030-01-03", "date_to": "2030-01-01"},
        {"date_from": "2030-01-03T00:00:00+05:30", "date_to": "2030-01-02"},
    ],
)
def test_reversed_or_empty_effective_ranges_have_documented_error(event_client, params):
    client, _, customer = event_client
    response = client.get("/api/events/search", params=params, headers=customer)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_RANGE"


@pytest.mark.parametrize("query", ["unknown=1", "scope=upcoming&scope=all"])
def test_catalogue_rejects_unknown_or_repeated_queries(event_client, query):
    client, admin, _ = event_client
    assert client.get("/api/events?" + query, headers=admin).status_code == 422


def test_search_does_not_conflict_with_dynamic_id(event_client):
    client, _, customer = event_client
    assert client.get("/api/events/search", headers=customer).status_code == 200
    assert client.get("/api/events/not-a-uuid", headers=customer).status_code == 422
    assert client.get("/api/events/" + str(uuid4()), headers=customer).status_code == 404
