"""`Client.disconnect` — close the connection and the session."""

from __future__ import annotations

import contextlib
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def disconnect(self: Client) -> None:
    """Close the connection to Telegram and the session file.

    Raises:
        ConnectionError: the client is not connected, or still initialized
            (:meth:`terminate` it first).
    """
    if not self.is_connected:
        raise ConnectionError("Client is already disconnected")
    if self.is_initialized:
        raise ConnectionError("Can't disconnect an initialized client")
    if self._client is not None:
        with contextlib.suppress(Exception):
            await self._call(self._client.stop, False)
    self._client = None
    if self._memory_dir is not None:
        self._memory_dir.cleanup()
        self._memory_dir = None
