"""R01/R02/R14/R15 T101: configuration failure codes never disclose input."""

import pytest

CANARY = "PRIVATE-DO-NOT-LOG-9bA7dE2fK8mL6qR4"
DATABASE = f"postgresql+psycopg://evently_test:{CANARY}@test-db:5432/evently_test"


@pytest.fixture
def configuration(monkeypatch):
    values = {
        "EVENTLY_ENVIRONMENT": "production",
        "EVENTLY_DATABASE_URL": DATABASE,
        "EVENTLY_JWT_SECRET": CANARY,
        "EVENTLY_CORS_ORIGINS": '["https://evently-ticket-booking.onrender.com"]',
        "PORT": "10000",
    }
    for key in (
        "EVENTLY_INITIALIZE_DEMO",
        "EVENTLY_INITIALIZE_ADMIN",
        "EVENTLY_INITIALIZE_DATABASE",
        "EVENTLY_JWT_ISSUER",
        "EVENTLY_JWT_AUDIENCE",
    ):
        monkeypatch.delenv(key, raising=False)
    for key, value in values.items():
        monkeypatch.setenv(key, value)


@pytest.mark.parametrize(
    "field,value,code",
    [
        ("PORT", CANARY, "CONFIG_PORT"),
        ("PORT", "0", "CONFIG_PORT"),
        ("PORT", "65536", "CONFIG_PORT"),
        ("EVENTLY_ENVIRONMENT", "Production", "CONFIG_ENVIRONMENT"),
        ("EVENTLY_ENVIRONMENT", "development", "CONFIG_ENVIRONMENT"),
        ("EVENTLY_DATABASE_URL", None, "CONFIG_DATABASE_URL"),
        ("EVENTLY_DATABASE_URL", CANARY, "CONFIG_DATABASE_URL_FORMAT"),
        ("EVENTLY_DATABASE_URL", DATABASE.replace("+psycopg", ""), "CONFIG_DATABASE_URL_DRIVER"),
        ("EVENTLY_DATABASE_URL", DATABASE + "?sslmode=require", "CONFIG_DATABASE_URL_QUERY"),
        (
            "EVENTLY_DATABASE_URL",
            DATABASE.replace(":5432", ":not-a-port"),
            "CONFIG_DATABASE_URL_FORMAT",
        ),
        (
            "EVENTLY_DATABASE_URL",
            "postgresql+psycopg://user:secret@/app",
            "CONFIG_DATABASE_URL_TARGET",
        ),
        ("EVENTLY_JWT_SECRET", None, "CONFIG_JWT_SECRET"),
        ("EVENTLY_JWT_SECRET", "short", "CONFIG_JWT_SECRET"),
        ("EVENTLY_JWT_SECRET", "test-only-" + CANARY, "CONFIG_JWT_SECRET"),
        ("EVENTLY_JWT_ISSUER", " ", "CONFIG_JWT_ISSUER"),
        ("EVENTLY_JWT_AUDIENCE", " ", "CONFIG_JWT_AUDIENCE"),
        (
            "EVENTLY_CORS_ORIGINS",
            "[https://evently-ticket-booking.onrender.com]",
            "CONFIG_CORS_ORIGINS_JSON",
        ),
        (
            "EVENTLY_CORS_ORIGINS",
            "https://evently-ticket-booking.onrender.com",
            "CONFIG_CORS_ORIGINS_JSON",
        ),
        ("EVENTLY_CORS_ORIGINS", '["https://events.example.com/"]', "CONFIG_CORS_ORIGINS"),
        ("EVENTLY_CORS_ORIGINS", '["http://events.example.com"]', "CONFIG_CORS_ORIGINS"),
        ("EVENTLY_CORS_ORIGINS", '["https://[invalid"]', "CONFIG_CORS_ORIGINS"),
        ("EVENTLY_CORS_ORIGINS", '{"private":"' + CANARY + '"}', "CONFIG_CORS_ORIGINS"),
        ("EVENTLY_INITIALIZE_DEMO", "true", "CONFIG_INITIALIZE_DEMO"),
        ("EVENTLY_INITIALIZE_ADMIN", " 1 ", "CONFIG_INITIALIZE_ADMIN"),
    ],
)
def test_configuration_errors_have_allowlisted_codes_without_values(
    configuration, monkeypatch, capsys, field, value, code
):
    from app.startup import main

    if value is None:
        monkeypatch.delenv(field, raising=False)
    else:
        monkeypatch.setenv(field, value)
    assert main() == 1
    output = capsys.readouterr()
    assert f"[{code}]" in output.err
    assert output.out == ""
    assert CANARY not in output.err and DATABASE not in output.err
    assert "Traceback" not in output.err and "ValidationError" not in output.err


@pytest.mark.parametrize("target", [None, "evently-db", "evently_test "])
def test_database_acknowledgement_reports_its_field_without_echoing_target(
    configuration, monkeypatch, capsys, target
):
    from app.startup import main

    monkeypatch.setenv("EVENTLY_INITIALIZE_DEMO", "1")
    if target is not None:
        monkeypatch.setenv("EVENTLY_INITIALIZE_DATABASE", target)
    assert main() == 1
    output = capsys.readouterr().err
    assert "[CONFIG_INITIALIZE_DATABASE]" in output
    assert CANARY not in output and DATABASE not in output
    if target:
        assert target not in output


@pytest.mark.parametrize(
    "field,value,code",
    [
        ("EVENTLY_ADMIN_NAME", "", "CONFIG_ADMIN_NAME"),
        ("EVENTLY_ADMIN_NAME", "Bad\x00name", "CONFIG_ADMIN_NAME"),
        ("EVENTLY_ADMIN_EMAIL", CANARY, "CONFIG_ADMIN_EMAIL"),
        ("EVENTLY_ADMIN_PASSWORD", "short", "CONFIG_ADMIN_PASSWORD"),
        ("EVENTLY_ADMIN_PASSWORD", CANARY * 5, "CONFIG_ADMIN_PASSWORD"),
    ],
)
def test_admin_validation_names_only_the_invalid_field(
    configuration, monkeypatch, capsys, field, value, code
):
    from app.startup import main

    for key, data in {
        "EVENTLY_INITIALIZE_ADMIN": "1",
        "EVENTLY_INITIALIZE_DATABASE": "evently_test",
        "EVENTLY_ADMIN_NAME": "Administrator",
        "EVENTLY_ADMIN_EMAIL": "admin@example.com",
        "EVENTLY_ADMIN_PASSWORD": CANARY,
    }.items():
        monkeypatch.setenv(key, data)
    # NUL cannot be put into an OS environment; exercise the same schema boundary
    # through the injected environment read used by startup.
    if "\x00" in value:
        from app import startup

        original = startup.os.environ.get
        monkeypatch.setattr(
            startup.os.environ,
            "get",
            lambda key, default=None: value if key == field else original(key, default),
        )
    else:
        monkeypatch.setenv(field, value)
    assert main() == 1
    output = capsys.readouterr().err
    assert f"[{code}]" in output
    assert CANARY not in output and DATABASE not in output
    assert "admin@example.com" not in output and "Bad" not in output


def test_database_construction_failure_is_a_safe_stage_code(configuration, monkeypatch, capsys):
    from app import startup

    def unavailable(settings):
        raise RuntimeError(CANARY + DATABASE)

    monkeypatch.setattr(startup, "Database", unavailable)
    assert startup.main() == 1
    output = capsys.readouterr().err
    assert "[CONFIG_DATABASE_SETUP]" in output
    assert CANARY not in output and DATABASE not in output


def test_unexpected_admin_schema_failure_is_not_mislabelled_as_database_setup(
    configuration, monkeypatch, capsys
):
    from app import startup

    monkeypatch.setenv("EVENTLY_INITIALIZE_ADMIN", "1")
    monkeypatch.setenv("EVENTLY_INITIALIZE_DATABASE", "evently_test")

    def unavailable(**values):
        raise RuntimeError(CANARY)

    monkeypatch.setattr(startup, "RegisterRequest", unavailable)
    assert startup.main() == 1
    output = capsys.readouterr().err
    assert "[CONFIG_ADMIN_VALIDATION]" in output
    assert CANARY not in output
