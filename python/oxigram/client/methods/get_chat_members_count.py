"""`Client.get_chat_members_count` — the number of members in a chat."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def get_chat_members_count(self: Client, chat_id: int | str) -> int:
    """The number of members in a chat."""
    resolved = await self._resolve_chat_id(chat_id)
    return int(await self._call(self._require_client().get_chat_members_count, resolved))
