"""`Client.terminate` — stop handling updates."""

from __future__ import annotations

import contextlib
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def terminate(self: Client) -> None:
    """Stop receiving updates and let the in-flight handlers finish; the
    client stays connected, so they can still make requests. A connection
    takes updates once: after this, :meth:`disconnect`.

    Raises:
        ConnectionError: the client is not initialized.
    """
    if not self.is_initialized:
        raise ConnectionError("Client is already terminated")
    if self._client is not None:
        with contextlib.suppress(Exception):
            await self._call(self._client.stop, True)
    await self.dispatcher.stop()
    self.is_initialized = False
