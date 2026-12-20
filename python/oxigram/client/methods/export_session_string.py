"""`Client.export_session_string` — the session as a Pyrogram string."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ... import session_string

if TYPE_CHECKING:
    from .. import Client


async def export_session_string(self: Client) -> str:
    """Export the signed-in session as a Pyrogram session string.

    Pass the string as ``Client(name, session_string=...)``, in oxigram or in
    Pyrogram, to sign in later without logging in again. Keep it secret: it
    gives full access to the account.

    Returns:
        The session string.

    Raises:
        ConnectionError: When the client isn't connected.
        ValueError: When the session isn't signed in.

    Example:
        ```python
        async with app:
            session = await app.export_session_string()

        # Later, without logging in again
        app = Client("my_account", api_id=12345, api_hash="...", session_string=session)
        ```
    """
    exported = self._require_client().export_session()
    if exported is None:
        raise ValueError("the session is not signed in")
    return session_string.pack(session_string.SessionString(*exported))
