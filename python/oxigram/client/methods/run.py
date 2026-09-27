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
    """Start the client, idle until a signal, then stop.

    If a coroutine is passed, run it to completion instead (Pyrogram
    semantics).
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
