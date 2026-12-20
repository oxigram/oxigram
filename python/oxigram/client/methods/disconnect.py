"""`Client.disconnect` — close the connection and the session."""

from __future__ import annotations

import contextlib
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def disconnect(self: Client) -> None:
    """Close the connection to Telegram and the session.

    The last step of :meth:`Client.stop`. A client that is handling updates
    must be terminated first, with :meth:`Client.terminate`.

    Raises:
        ConnectionError: When the client isn't connected, or is still
            handling updates.

    Example:
        ```python
        await app.connect()
        me = await app.get_me()
        await app.disconnect()
        ```
    """
    if not self.is_connected:
        raise ConnectionError("Client is already disconnected")
    if self.is_initialized:
        raise ConnectionError("Can't disconnect an initialized client")
    if self._client is not None:
        with contextlib.suppress(Exception):
            await self._call(self._client.stop, False)
    self._client = None
