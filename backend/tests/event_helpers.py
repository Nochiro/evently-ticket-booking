from datetime import UTC, datetime
from uuid import UUID

NOW = datetime(2030, 1, 1, tzinfo=UTC)


class AuthHeaders(dict[str, str]):
    def __repr__(self) -> str:
        return "<authorization withheld>"


ADMIN_ID = UUID(int=1)
CUSTOMER_ID = UUID(int=2)
EVENT = {
    "event_code": "  evening-1  ",
    "name": "  Evening Concert  ",
    "venue": "  Paper Hall  ",
    "category": " Music ",
    "event_datetime": "2030-01-02T18:00:00+05:30",
    "ticket_price": "125.50",
    "available_seats": 10,
}


def create_event(client, headers, **changes):
    response = client.post("/api/events", json={**EVENT, **changes}, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()
