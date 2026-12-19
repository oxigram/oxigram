"""`Client.connect` — open the session, without signing in or updates."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING

from ... import bridge

if TYPE_CHECKING:
    from .. import Client


async def connect(self: Client) -> bool:
    """Open the session file and connect to Telegram. Returns whether the
    session is already signed in; :meth:`start` also signs in and starts
    handling updates.

    Raises:
        ConnectionError: the client is already connected.
        ValueError: ``api_id``/``api_hash`` are missing.
    """
    if self.is_connected:
        raise ConnectionError("Client is already connected")
    if not self.api_id or not self.api_hash:
        raise ValueError("api_id and api_hash are required (get yours at https://my.telegram.org)")

    self.loop = asyncio.get_running_loop()
    self.workdir.mkdir(parents=True, exist_ok=True)
    session_path = self.workdir / f"{self.name}.oxigram.session"
    self._client = bridge.load_native().PyClient(self.api_id, self.api_hash, str(session_path))
    return bool(await self._call(self._require_client().is_authorized))
