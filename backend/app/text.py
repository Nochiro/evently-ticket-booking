def database_text(value: str) -> str:
    """Reject text PostgreSQL cannot store before opening a write transaction."""
    if "\x00" in value:
        raise ValueError("Text cannot contain NUL")
    try:
        value.encode("utf-8")
    except UnicodeError:
        raise ValueError("Use valid Unicode text") from None
    return value
