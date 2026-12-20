"""`Client.start` — connect, sign in, and start handling updates."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from ...types import User

if TYPE_CHECKING:
    from .. import Client

log = logging.getLogger(__name__)


async def start(self: Client, bot_token: str | None = None) -> Client:
    """Start the client: connect, sign in if needed, and start handling updates.

    This runs :meth:`Client.connect`, signs in when the session isn't signed in
    yet, loads your account into ``app.me``, then runs :meth:`Client.initialize`
    (plugins, updates). Signing in uses ``bot_token``, else the client's own
    ``bot_token``; with neither, it asks on the terminal for a phone number or a
    bot token, then the login code and, if the account has one, the two-step
    verification password (or a recovery code). A session that is already
    signed in skips all of that.

    ``async with app:`` calls this on entry and :meth:`Client.stop` on exit. If
    anything fails halfway, the client is stopped again before the error
    propagates.

    Args:
        bot_token: The bot token from @BotFather to sign in with, when the
            session isn't signed in yet. Overrides the ``bot_token`` given to
            the client.

    Returns:
        The client itself, started.

    Raises:
        ConnectionError: When the client is already started.

    Example:
        ```python
        from oxigram import Client

        app = Client("my_account", api_id=12345, api_hash="0123456789abcdef")


        async def main():
            await app.start()
            await app.send_message("me", "Started!")
            await app.stop()

            # The same, with the client stopped even if the body raises
            async with app:
                await app.send_message("me", "Started!")
        ```
    """
    if self.is_connected:
        raise ConnectionError("Client is already started")

    is_authorized = await self.connect()
    try:
        token = bot_token or self.bot_token
        if not is_authorized:
            if token:
                me = await self._call(self._require_client().sign_in_bot, token)
                if me:
                    log.info("Signed in as %s", me.get("username"))
            else:
                await self._authorize()

        self.me = User._parse(self, await self._call(self._require_client().get_me))
        await self.initialize()
        log.info("Client started (%s)", self.me.username if self.me else "?")
        return self
    except Exception:
        await self._hard_stop()
        raise
