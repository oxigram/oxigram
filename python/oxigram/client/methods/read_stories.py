"""`Client.read_stories` — mark a chat's stories as seen."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def read_stories(self: Client, chat_id: int | str, max_id: int = 0) -> list[int]:
    """Mark a chat's stories up to ``max_id`` as seen (0: all of them);
    returns the ids that were newly marked."""
    resolved = await self._resolve_chat_id(chat_id)
    return list(
        await self._call(self._require_client().read_stories, resolved, max_id or (1 << 31) - 1)
    )
