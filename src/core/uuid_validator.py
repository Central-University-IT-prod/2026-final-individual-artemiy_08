"""Validate UUID path params; raise NotFoundError (404) if invalid."""

from uuid import UUID

from exceptions import NotFoundError


def ensure_uuid(value: str) -> str:
    """Raise NotFoundError if value is not a valid UUID. Return value otherwise."""
    try:
        UUID(str(value))
    except (ValueError, TypeError):
        raise NotFoundError("Resource not found", {"id": value})
    return value
