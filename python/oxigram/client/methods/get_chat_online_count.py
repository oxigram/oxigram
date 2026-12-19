"""`Client.get_chat_online_count` — how many members of a chat are online."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def get_chat_online_count(self: Client, chat_id: int | str) -> int:
    """How many members of a chat are online right now."""
    resolved = await self._resolve_chat_id(chat_id)
    return await self._call(self._require_client().get_chat_online_count, resolved)
