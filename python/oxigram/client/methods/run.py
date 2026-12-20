"""`Client.run` / `_run_idle` — start, idle until a signal, stop."""

from __future__ import annotations

import asyncio
import contextlib
from collections.abc import Coroutine
from typing import TYPE_CHECKING, Any

from ..base import idle

if TYPE_CHECKING:
    from .. import Client


def run(self: Client, coroutine: Coroutine[Any, Any, Any] | None = None) -> None:
    """Start the client, wait for a stop signal, then stop it.

    This is the usual last line of a bot script: it calls :meth:`Client.start`
    (unless the client is already started), blocks in :func:`~oxigram.idle`
    until the process gets SIGINT (Ctrl+C), SIGTERM or SIGABRT, then calls
    :meth:`Client.stop`. Given a coroutine, it runs that coroutine to
    completion instead, without starting the client, as Pyrogram does.

    It runs its own event loop (with :func:`asyncio.run`), so call it from
    plain synchronous code, not from inside a running event loop.

    Args:
        coroutine: A coroutine to run to completion instead of starting the
            client and idling.

    Example:
        ```python
        from oxigram import Client, filters

        app = Client("my_bot", api_id=12345, api_hash="0123456789abcdef", bot_token="...")


        @app.on_message(filters.private)
        async def echo(client, message):
            await message.reply(message.text)


        app.run()

        # Or, instead of app.run(), run your own entry point
        async def main():
            async with app:
                await app.send_message("me", "Hi")

        app.run(main())
        ```
    """
    if coroutine is not None:
        asyncio.run(coroutine)
        return
    asyncio.run(self._run_idle())


async def _run_idle(self: Client) -> None:
    if not self.is_started:
        await self.start()
    try:
        await idle()
    finally:
        with contextlib.suppress(ConnectionError):
            await self.stop()
