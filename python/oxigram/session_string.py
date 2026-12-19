"""Pyrogram's session strings: a logged-in session packed into one
URL-safe base64 string (``Client.export_session_string``, and the
``session_string`` constructor argument).

The current layout is ``>BI?256sQ?``: DC id, API id, test-mode flag, the
256-byte auth key, user id and bot flag. Strings from older Pyrogram
releases carry no API id and a 32- or 64-bit user id; they are read too.
"""

from __future__ import annotations

import base64
import struct
from typing import NamedTuple

_FORMAT = ">BI?256sQ?"
# Older layouts, by their packed size: (dc, test mode, key, user id, bot).
_OLD_FORMATS = {
    struct.calcsize(">B?256sI?"): ">B?256sI?",
    struct.calcsize(">B?256sQ?"): ">B?256sQ?",
}


class SessionString(NamedTuple):
    dc_id: int
    api_id: int | None
    test_mode: bool
    auth_key: bytes
    user_id: int
    is_bot: bool


def pack(session: SessionString) -> str:
    """The session as a session string."""
    packed = struct.pack(
        _FORMAT,
        session.dc_id,
        session.api_id or 0,
        session.test_mode,
        session.auth_key,
        session.user_id,
        session.is_bot,
    )
    return base64.urlsafe_b64encode(packed).decode().rstrip("=")


def unpack(text: str) -> SessionString:
    """Read a session string of any Pyrogram layout.

    Raises:
        ValueError: the string is not a session string.
    """
    try:
        data = base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))
    except (ValueError, TypeError) as e:
        raise ValueError("invalid session string") from e
    if len(data) == struct.calcsize(_FORMAT):
        dc_id, api_id, test_mode, auth_key, user_id, is_bot = struct.unpack(_FORMAT, data)
        return SessionString(dc_id, api_id, test_mode, auth_key, user_id, is_bot)
    old = _OLD_FORMATS.get(len(data))
    if old is None:
        raise ValueError("invalid session string")
    dc_id, test_mode, auth_key, user_id, is_bot = struct.unpack(old, data)
    return SessionString(dc_id, None, test_mode, auth_key, user_id, is_bot)
