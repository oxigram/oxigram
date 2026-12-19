"""`Client.set_slow_mode` — set a supergroup's slow-mode delay."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def set_slow_mode(self: Client, chat_id: int | str, seconds: int | None) -> bool:
    """Set how many seconds members must wait between messages; ``None``
    or 0 turns slow mode off."""
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(self._require_client().set_slow_mode, resolved, seconds or 0)
    return True
