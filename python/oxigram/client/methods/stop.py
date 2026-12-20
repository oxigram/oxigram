"""`Client.stop` / `_do_stop` / `_hard_stop` — the shutdown order."""

from __future__ import annotations

import contextlib
import inspect
import logging
from typing import TYPE_CHECKING

log = logging.getLogger(__name__)
if TYPE_CHECKING:
    from .. import Client


async def stop(self: Client, block: bool = True) -> Client:
    """Stop the client: stop handling updates, then disconnect.

    Updates stop arriving first and the handlers already running are allowed to
    finish (they can still make requests), then the connection and the session
    are closed (see :meth:`Client.terminate` and :meth:`Client.disconnect`). A
    disconnect handler, if one is registered, is called last.

    Args:
        block: Wait until the client has stopped. Turn it off to stop from
            inside a handler: a blocking stop waits for the running handlers to
            finish, including the one calling it. The stop then runs in the
            background and this returns at once.

    Returns:
        The client itself.

    Raises:
        ConnectionError: When the client is already stopped.

    Example:
        ```python
        await app.start()
        ...
        await app.stop()

        # From inside a handler
        @app.on_message(filters.command("quit") & filters.me)
        async def quit(client, message):
            await client.stop(block=False)
        ```
    """
    if not self.is_connected:
        raise ConnectionError("Client is already stopped")

    if block:
        await self._do_stop()
    else:
        task = self._require_loop().create_task(self._do_stop())
        self._background_tasks.add(task)
        task.add_done_callback(self._background_tasks.discard)

    return self


async def _do_stop(self: Client) -> None:
    # Shutdown order: stop feeding updates, let the dispatcher drain
    # (in-flight handlers may still send), only then disconnect.
    if self.is_initialized:
        await self.terminate()
    if self.is_connected:
        await self.disconnect()
    log.info("Client stopped")
    await _notify_disconnect(self)


async def _notify_disconnect(self: Client) -> None:
    """Call the DisconnectHandler callback, if any; its failure is logged."""
    callback = self.disconnect_handler
    if callback is None:
        return
    try:
        result = callback(self)
        if inspect.isawaitable(result):
            await result
    except Exception:
        log.exception("The disconnect handler failed")


async def _hard_stop(self: Client) -> None:
    """Best-effort stop used when start() fails halfway."""
    if self._client is not None:
        with contextlib.suppress(Exception):
            await self._call(self._client.stop, False)
    self._client = None
    self.is_initialized = False
    if self.dispatcher.worker_tasks or self.dispatcher.pump_task:
        with contextlib.suppress(Exception):
            await self.dispatcher.stop()
