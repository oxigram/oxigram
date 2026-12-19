"""Small conversions shared across the client layer."""

from __future__ import annotations

from datetime import datetime


def datetime_to_timestamp(value: datetime | None) -> int | None:
    """A ``datetime`` argument as the unix time the wire wants."""
    return int(value.timestamp()) if value is not None else None


def timestamp_to_datetime(value: int | None) -> datetime | None:
    """A wire unix time as a local ``datetime``."""
    return datetime.fromtimestamp(value) if value else None


# Marked (Bot API) ids: users are positive, basic groups negative, and
# channels sit below this offset (-100 followed by the bare id).
MAX_CHANNEL_ID = -1000000000000


def get_channel_id(peer_id: int) -> int:
    """The bare channel id of a marked one (``-1001234`` → ``1234``), and
    back: the operation is its own inverse."""
    return MAX_CHANNEL_ID - peer_id


def get_peer_type(peer_id: int) -> str:
    """``"user"``, ``"chat"`` (basic group) or ``"channel"`` for a marked id.

    Raises:
        ValueError: ``peer_id`` is 0.
    """
    if peer_id > 0:
        return "user"
    if peer_id < MAX_CHANNEL_ID:
        return "channel"
    if peer_id < 0:
        return "chat"
    raise ValueError(f"Peer id invalid: {peer_id}")
