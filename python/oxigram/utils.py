"""Small conversions shared across the client layer."""

from __future__ import annotations

from datetime import datetime


def datetime_to_timestamp(value: datetime | None) -> int | None:
    """A ``datetime`` argument as the unix time the wire wants, like Pyrogram."""
    return int(value.timestamp()) if value is not None else None


def timestamp_to_datetime(value: int | None) -> datetime | None:
    """A wire unix time as a local ``datetime``, like Pyrogram."""
    return datetime.fromtimestamp(value) if value else None
