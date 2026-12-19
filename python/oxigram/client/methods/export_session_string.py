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
    exported = self._require_client().export_auth_key()
    me = self.me or await self.get_me()
    if exported is None or me.id is None:
        raise ValueError("the session is not signed in")
    dc_id, auth_key = exported
    return session_string.pack(
        session_string.SessionString(
            dc_id=dc_id,
            api_id=self.api_id,
            test_mode=self.test_mode,
            auth_key=auth_key,
            user_id=me.id,
            is_bot=bool(me.is_bot),
        )
    )
