"""`Client.get_album_stories` — the stories in an album."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import TYPE_CHECKING

from ._stories import stories_from

if TYPE_CHECKING:
    from ...types import Story
    from .. import Client


async def get_album_stories(
    self: Client, chat_id: int | str, album_id: int, limit: int = 0
) -> AsyncIterator[Story]:
    """Iterate over the stories in a story album, in the album's order.
    ``limit`` 0 means all of them."""
    resolved = await self._resolve_chat_id(chat_id)
    total = abs(limit) or (1 << 31) - 1
    current = 0
    while True:
        payload = await self._call(
            self._require_client().get_album_stories_page,
            resolved,
            album_id,
            current,
            min(100, total - current),
        )
        stories = stories_from(self, payload)
        if not stories:
            return
        for story in stories:
            yield story
            current += 1
            if current >= total:
                return
