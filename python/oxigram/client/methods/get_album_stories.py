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
    """Iterate over the stories in a story album.

    Stories are fetched 100 at a time as you iterate.

    Args:
        chat_id: The user or channel the album belongs to: a numeric chat id,
            a username (with or without ``@``), or ``"me"`` / ``"self"`` for
            your own.
        album_id: The id of the album.
        limit: How many stories to yield at most. ``0``, the default, yields
            all of them.

    Yields:
        The album's stories, in the album's order.

    Example:
        ```python
        async for story in app.get_album_stories("username", album_id):
            print(story.id)
        ```
    """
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
