"""`Client.search_stories` — public stories with a hashtag or cashtag."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import TYPE_CHECKING

from ...types import Story

if TYPE_CHECKING:
    from .. import Client


async def search_stories(
    self: Client, hashtag: str, chat_id: int | str | None = None, limit: int = 0
) -> AsyncIterator[Story]:
    """Iterate over public stories with a hashtag or cashtag in their caption.

    The search covers all of Telegram, or one chat's stories with
    ``chat_id``. Stories are fetched 100 at a time as you iterate.

    Args:
        hashtag: The hashtag (``"#tag"``) or cashtag (``"$TAG"``) to search
            for.
        chat_id: Search only the stories of this user or channel: a numeric
            chat id or a username (with or without ``@``).
        limit: How many stories to yield at most. ``0``, the default, yields
            all of them.

    Yields:
        The matching stories.

    Example:
        ```python
        async for story in app.search_stories("#travel", limit=20):
            print(story.chat.id, story.id)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id) if chat_id is not None else None
    total = abs(limit) or (1 << 31) - 1
    current = 0
    offset = ""
    while True:
        page = await self._call(
            self._require_client().search_stories_page,
            hashtag,
            resolved,
            offset,
            min(100, total - current),
        )
        for data in page["stories"]:
            yield Story._parse(self, data)
            current += 1
            if current >= total:
                return
        offset = page.get("next_offset") or ""
        if not page["stories"] or not offset:
            return
