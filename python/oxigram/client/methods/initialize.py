"""`Client.initialize` — load plugins and start handling updates."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client

log = logging.getLogger(__name__)


async def initialize(self: Client) -> None:
    """Load the plugins and start receiving and dispatching updates.

    The last step of :meth:`Client.start`, for a client that is connected and
    signed in. Plugins are loaded before the first update is dispatched, so
    none is missed. With ``no_updates``, no updates are received; with
    ``catch_up``, the updates that arrived while the client was offline are
    received first.

    Raises:
        ConnectionError: When the client isn't connected, or is already
            initialized.

    Example:
        ```python
        await app.connect()
        await app.sign_in_bot("123456:ABC-DEF")
        await app.initialize()
        ```
    """
    if not self.is_connected:
        raise ConnectionError("Can't initialize a disconnected client")
    if self.is_initialized:
        raise ConnectionError("Client is already initialized")

    if not self.no_updates:
        await self._call(self._require_client().start_updates, self.catch_up)
    # Plugins load before the dispatcher starts consuming updates, so no
    # early update is lost.
    if self.plugins:
        count = self.load_plugins(self.plugins)
        log.info("Loaded %d handlers from plugins", count)
    await self.dispatcher.start()
    self.is_initialized = True
