"""`Client.read_chat_history` — mark a chat's messages as read."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def read_chat_history(self: Client, chat_id: int | str, max_id: int = 0) -> bool:
    """Mark the messages of a chat as read, up to ``max_id`` (0: all)."""
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(self._require_client().read_chat_history, resolved, max_id)
    return True
