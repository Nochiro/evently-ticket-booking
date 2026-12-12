"""R02/R11 T05/T45/T61: documented schemas and private DB failure handling."""

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text
from sqlalchemy.exc import ProgrammingError

from app.config import Settings
from app.database import Database
from app.main import create_app


def test_auth_openapi_documents_actual_error_envelope():
    schema = create_app().openapi()
    expected = {
        "/api/auth/register": ("post", {"201", "409", "415", "422", "500", "503"}),
        "/api/auth/login": ("post", {"200", "401", "415", "422", "500", "503"}),
        "/api/auth/me": ("get", {"200", "401", "500", "503"}),
    }
    for path, (method, statuses) in expected.items():
        responses = schema["paths"][path][method]["responses"]
        assert statuses <= responses.keys()
        for status in statuses - {"200", "201"}:
            assert responses[status]["content"]["application/json"]["schema"] == {
                "$ref": "#/components/schemas/ErrorResponse"
            }
    user_fields = schema["components"]["schemas"]["UserResponse"]["properties"]
    assert "password_hash" not in user_fields
    assert "password" not in user_fields
    assert schema["paths"]["/api/auth/me"]["get"]["security"] == [{"HTTPBearer": []}]


def test_database_failure_does_not_escape_to_server_exception_logging(database: Engine):
    command.upgrade(Config("alembic.ini"), "head")
    with TestClient(create_app()) as client:
        with database.begin() as connection:
            connection.execute(text("DROP TABLE users CASCADE"))
        response = client.post(
            "/api/auth/login", json={"email": "private@example.com", "password": "private-password"}
        )
        assert response.status_code == 500
        assert response.json()["error"]["code"] == "INTERNAL_ERROR"


def test_sqlalchemy_error_hides_bound_parameters(database: Engine):
    store = Database(Settings())
    try:
        with pytest.raises(ProgrammingError) as failure, store.session() as session:
            session.execute(
                text("SELECT :identity FROM nonexistent_table"), {"identity": "private@example.com"}
            )
        assert "private@example.com" not in str(failure.value)
    finally:
        store.close()
