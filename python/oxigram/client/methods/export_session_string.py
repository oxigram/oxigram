"""`Client.export_session_string` — the session as a Pyrogram string."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ... import session_string

if TYPE_CHECKING:
    from .. import Client


async def export_session_string(self: Client) -> str:
    """The signed-in session as a Pyrogram session string: pass it as
    ``Client(name, session_string=...)`` (here or in Pyrogram) to sign in
    without logging in again. Keep it secret: it grants full access.

    Raises:
        ConnectionError: the client is not connected.
        ValueError: the session is not signed in.
    """
    exported = self._require_client().export_session()
    if exported is None:
        raise ValueError("the session is not signed in")
    return session_string.pack(session_string.SessionString(*exported))
