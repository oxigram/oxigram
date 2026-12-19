"""`Client.start` — connect, sign in, and start handling updates."""

from __future__ import annotations

import json
import logging
from typing import TYPE_CHECKING

from ...types import User

if TYPE_CHECKING:
    from .. import Client

log = logging.getLogger(__name__)


async def start(self: Client, bot_token: str | None = None) -> Client:
    """:meth:`connect`, sign in when the session is not (with the bot
    token, else interactively), then :meth:`initialize`."""
    if self.is_connected:
        raise ConnectionError("Client is already started")

    is_authorized = await self.connect()
    try:
        token = bot_token or self.bot_token
        if not is_authorized:
            if token:
                me = await self._call(self._require_client().sign_in_bot, token)
                if me:
                    log.info("Signed in as %s", json.loads(me).get("username"))
            else:
                await self._authorize()

        self.me = User._parse(self, json.loads(await self._call(self._require_client().get_me)))
        await self.initialize()
        log.info("Client started (%s)", self.me.username if self.me else "?")
        return self
    except Exception:
        await self._hard_stop()
        raise
