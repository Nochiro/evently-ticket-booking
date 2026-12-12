"""R05/T17: invalid PostgreSQL text is a client error, without narrowing valid descriptions."""

import json

import pytest
from event_helpers import EVENT, create_event
from sqlalchemy import Engine, text


@pytest.mark.parametrize("field", ["name", "venue", "category", "description"])
@pytest.mark.parametrize("invalid", ["bad\x00text", "bad\ud800text"])
def test_unrepresentable_text_is_rejected_before_database_write(
    event_client, database: Engine, field, invalid
):
    client, admin, _ = event_client
    response = client.post(
        "/api/events",
        content=json.dumps({**EVENT, field: invalid}),
        headers={**admin, "Content-Type": "application/json"},
    )
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    with database.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM events")) == 0


def test_invalid_text_update_does_not_change_event(event_client):
    client, admin, _ = event_client
    original = create_event(client, admin)
    path = "/api/events/" + original["id"]
    assert (
        client.put(path, json={"description": "invalid\x00description"}, headers=admin).status_code
        == 422
    )
    assert client.get(path, headers=admin).json() == original


def test_valid_multiline_unicode_description_remains_supported(event_client):
    client, admin, _ = event_client
    description = "Concert 夏\nSecond line\twith tab"
    assert create_event(client, admin, description=description)["description"] == description
