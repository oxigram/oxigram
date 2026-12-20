"""`Client.get_pinned_stories` — the stories a chat keeps on its profile."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import TYPE_CHECKING

from ._stories import stories_from

if TYPE_CHECKING:
    from ...types import Story
    from .. import Client


async def get_pinned_stories(
    self: Client, chat_id: int | str, limit: int = 0
) -> AsyncIterator[Story]:
    """Iterate over the stories a user or channel keeps on its profile.

    These stay visible after they expire. Stories are fetched 100 at a time
    as you iterate.

    Args:
        chat_id: The user or channel whose stories to get: a numeric chat id, a
            username (with or without ``@``), or ``"me"`` / ``"self"`` for your
            own.
        limit: How many stories to yield at most. ``0``, the default, yields
            all of them.

    Yields:
        The profile's stories, newest first.

    Example:
        ```python
        async for story in app.get_pinned_stories("username", limit=10):
            print(story.id, story.caption)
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
            False,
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
