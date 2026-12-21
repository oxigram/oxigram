"""Small conversions shared across the client layer, and the helpers
Pyrogram's ``pyrogram.utils`` offers bots (peer ids, dates, inline message
ids, the two-step password math)."""

from __future__ import annotations

import base64
import hashlib
import struct
from datetime import UTC, datetime, timedelta
from typing import Any, overload


@overload
def datetime_to_timestamp(value: datetime) -> int: ...
@overload
def datetime_to_timestamp(value: None) -> None: ...
@overload
def datetime_to_timestamp(value: datetime | None) -> int | None: ...
def datetime_to_timestamp(value: datetime | None) -> int | None:
    """A ``datetime`` argument as the unix time the wire wants."""
    if value is None:
        return None
    try:
        return int(value.timestamp())
    except OSError:
        # Windows can't convert a naive local datetime within a day of the
        # epoch (CPython probes the local time a day earlier, before 1970).
        return _naive_local_to_timestamp(value)


def _naive_local_to_timestamp(value: datetime) -> int:
    """``value.timestamp()`` for a naive local time near the epoch, taking
    the local UTC offset from two days after it."""
    probe = 2 * 86400
    offset = datetime.fromtimestamp(probe) - datetime.fromtimestamp(probe, UTC).replace(tzinfo=None)
    return int((value - offset - datetime(1970, 1, 1)) / timedelta(seconds=1))


def timestamp_to_datetime(value: int | None) -> datetime | None:
    """A wire unix time as a local ``datetime``."""
    return datetime.fromtimestamp(value) if value else None


def zero_datetime() -> datetime:
    """The unix epoch, in UTC (Pyrogram's "no date", e.g. a ban forever)."""
    return datetime.fromtimestamp(0, UTC)


# Marked (Bot API) ids: users are positive, basic groups negative, and
# channels sit below this offset (-100 followed by the bare id).
MIN_CHANNEL_ID = -1002147483647
MAX_CHANNEL_ID = -1000000000000
MIN_CHAT_ID = -2147483647
MAX_USER_ID_OLD = 2147483647
MAX_USER_ID = 999999999999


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


def get_raw_peer_id(peer: Any) -> int | None:
    """The bare id of a raw ``Peer*`` object."""
    for field in ("user_id", "chat_id", "channel_id"):
        value = getattr(peer, field, None)
        if value is not None:
            return value
    return None


def get_peer_id(peer: Any) -> int:
    """The marked id of a raw ``Peer*`` object.

    Raises:
        ValueError: ``peer`` is not a peer.
    """
    from . import raw

    if isinstance(peer, raw.types.PeerUser):
        return peer.user_id
    if isinstance(peer, raw.types.PeerChat):
        return -peer.chat_id
    if isinstance(peer, raw.types.PeerChannel):
        return MAX_CHANNEL_ID - peer.channel_id
    raise ValueError(f"Peer type invalid: {peer}")


# Inline message ids: a raw `InputBotInlineMessageID` packed little-endian,
# then URL-safe base64 without padding (the Bot API's string form).
_INLINE_ID = "<iqq"  # dc_id, id, access_hash
_INLINE_ID_64 = "<iqiq"  # dc_id, owner_id, id, access_hash


def pack_inline_message_id(msg_id: Any) -> str:
    """A raw ``InputBotInlineMessageID`` (or its 64-bit form) as the
    inline message id string updates carry."""
    from . import raw

    if isinstance(msg_id, raw.types.InputBotInlineMessageID64):
        packed = struct.pack(
            _INLINE_ID_64, msg_id.dc_id, msg_id.owner_id, msg_id.id, msg_id.access_hash
        )
    else:
        packed = struct.pack(_INLINE_ID, msg_id.dc_id, msg_id.id, msg_id.access_hash)
    return base64.urlsafe_b64encode(packed).decode().rstrip("=")


def unpack_inline_message_id(inline_message_id: str) -> Any:
    """The raw ``InputBotInlineMessageID`` an inline message id names."""
    from . import raw

    data = base64.urlsafe_b64decode(inline_message_id + "=" * (-len(inline_message_id) % 4))
    if len(data) == struct.calcsize(_INLINE_ID):
        dc_id, message_id, access_hash = struct.unpack(_INLINE_ID, data)
        return raw.types.InputBotInlineMessageID(
            dc_id=dc_id, id=message_id, access_hash=access_hash
        )
    dc_id, owner_id, message_id, access_hash = struct.unpack(_INLINE_ID_64, data)
    return raw.types.InputBotInlineMessageID64(
        dc_id=dc_id, owner_id=owner_id, id=message_id, access_hash=access_hash
    )


def btoi(data: bytes) -> int:
    """Big-endian bytes as an integer."""
    return int.from_bytes(data, "big")


def itob(number: int) -> bytes:
    """An integer as 256 big-endian bytes (the two-step password math's
    number size)."""
    return number.to_bytes(256, "big")


def sha256(data: bytes) -> bytes:
    return hashlib.sha256(data).digest()


def xor(a: bytes, b: bytes) -> bytes:
    return bytes(left ^ right for left, right in zip(a, b, strict=True))


def compute_password_hash(algo: Any, password: str) -> bytes:
    """The two-step password hash (``x``) under ``algo``'s salts."""
    from .srp import password_hash

    return password_hash(password, algo.salt1, algo.salt2)


def compute_password_check(account_password: Any, password: str) -> Any:
    """The ``InputCheckPasswordSRP`` proving ``password`` against an
    ``account.Password`` reply."""
    from .srp import check_password

    return check_password(account_password, password)
