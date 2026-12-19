"""`Client.initialize` — load plugins and start handling updates."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client

log = logging.getLogger(__name__)


async def initialize(self: Client) -> None:
    """Load the plugins and start receiving and dispatching updates, on a
    connected, signed-in client.

    Raises:
        ConnectionError: the client is not connected, or already
            initialized.
    """
    if not self.is_connected:
        raise ConnectionError("Can't initialize a disconnected client")
    if self.is_initialized:
        raise ConnectionError("Client is already initialized")

    if not self.no_updates:
        await self._call(self._require_client().start_updates, True)
    # Plugins load before the dispatcher starts consuming updates, so no
    # early update is lost.
    if self.plugins:
        count = self.load_plugins(self.plugins)
        log.info("Loaded %d handlers from plugins", count)
    await self.dispatcher.start()
    self.is_initialized = True
