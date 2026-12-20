"""`Client.get_stories_archive` — every story a chat posted."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import TYPE_CHECKING

from ._stories import stories_from

if TYPE_CHECKING:
    from ...types import Story
    from .. import Client


async def get_stories_archive(
    self: Client, chat_id: int | str, limit: int = 0
) -> AsyncIterator[Story]:
    """Iterate over every story you or a channel you manage posted.

    Expired stories are included. Stories are fetched 100 at a time as you
    iterate.

    Args:
        chat_id: Whose archive to read: ``"me"`` / ``"self"`` for your own, or
            a channel you manage, by numeric chat id or username (with or
            without ``@``).
        limit: How many stories to yield at most. ``0``, the default, yields
            all of them.

    Yields:
        The stories, newest first.

    Example:
        ```python
        async for story in app.get_stories_archive("me"):
            print(story.id, story.date)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    total = abs(limit) or (1 << 31) - 1
    current = 0
    offset_id = 0
    while True:
        payload = await self._call(
            self._require_client().get_stories_page,
            resolved,
            True,
            offset_id,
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
        offset_id = stories[-1].id
