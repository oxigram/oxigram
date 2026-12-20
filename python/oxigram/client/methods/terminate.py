"""`Client.terminate` — stop handling updates."""

from __future__ import annotations

import contextlib
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def terminate(self: Client) -> None:
    """Stop receiving updates and let the running handlers finish.

    The first step of :meth:`Client.stop`. The client stays connected, so the
    handlers can still make requests while they finish. A connection receives
    updates only once: to get them again, :meth:`Client.disconnect` and
    connect anew.

    Raises:
        ConnectionError: When the client isn't handling updates.

    Example:
        ```python
        await app.terminate()
        await app.disconnect()
        ```
    """
    if not self.is_initialized:
        raise ConnectionError("Client is already terminated")
    if self._client is not None:
        with contextlib.suppress(Exception):
            await self._call(self._client.stop, True)
    await self.dispatcher.stop()
    self.is_initialized = False
