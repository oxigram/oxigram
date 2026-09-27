"""`Client.start` — connect, authorize (bot token), begin pumping updates."""

from __future__ import annotations

import asyncio
import json
import logging
from typing import TYPE_CHECKING

from ... import bridge
from ...types import User

if TYPE_CHECKING:
    from .. import Client

log = logging.getLogger(__name__)


async def start(self: Client, bot_token: str | None = None) -> Client:
    """Connect, authorize (bot token), and begin pumping updates."""
    if self.is_started:
        raise ConnectionError("Client is already started")

    if not self.api_id or not self.api_hash:
        raise ValueError("api_id and api_hash are required (get yours at https://my.telegram.org)")

    self.loop = asyncio.get_running_loop()
    self._native = bridge.load_native()

    self.workdir.mkdir(parents=True, exist_ok=True)
    session_path = self.workdir / f"{self.name}.oxigram.session"

    try:
        self._client = self._native.PyClient(self.api_id, self.api_hash, str(session_path))

        token = bot_token or self.bot_token
        if not await self._call(self._require_client().is_authorized):
            if token:
                me = await self._call(self._require_client().sign_in_bot, token)
                if me:
                    log.info("Signed in as %s", json.loads(me).get("username"))
            else:
                # No bot token: the interactive user flow (phone number,
                # login code, 2FA password — Pyrogram's `authorize()`).
                await self._authorize()

        if not self.no_updates:
            await self._call(self._require_client().start_updates, True)

        self.me = User._from_dict(json.loads(await self._call(self._require_client().get_me)))

        # Plugins load before the dispatcher starts consuming updates, so
        # no early update is lost (Pyrogram semantics).
        if self.plugins:
            count = self.load_plugins(self.plugins)
            log.info("Loaded %d handlers from plugins", count)

        await self.dispatcher.start()
        log.info("Client started (%s)", self.me.username if self.me else "?")
        return self
    except Exception:
        await self._hard_stop()
        raise
