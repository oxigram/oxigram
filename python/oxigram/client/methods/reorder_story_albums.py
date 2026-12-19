"""`Client.reorder_story_albums` — set the order of story albums."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def reorder_story_albums(self: Client, chat_id: int | str, album_ids: Iterable[int]) -> bool:
    """Show a chat's story albums in this order."""
    resolved = await self._resolve_chat_id(chat_id)
    return bool(
        await self._call(self._require_client().reorder_story_albums, resolved, list(album_ids))
    )
