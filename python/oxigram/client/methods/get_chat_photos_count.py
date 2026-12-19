"""`Client.get_chat_photos_count` — how many profile photos a chat has."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def get_chat_photos_count(self: Client, chat_id: int | str) -> int:
    """How many profile photos a user has, or how many times a group or
    channel changed its photo."""
    resolved = await self._resolve_chat_id(chat_id)
    return await self._call(self._require_client().get_chat_photos_count, resolved)
