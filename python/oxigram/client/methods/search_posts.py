"""`Client.search_posts` — search the posts of public channels."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import TYPE_CHECKING

from ...types import Message
from ...utils import datetime_to_timestamp

if TYPE_CHECKING:
    from .. import Client


async def search_posts(
    self: Client, hashtag: str | None = None, limit: int = 0, *, query: str | None = None
) -> AsyncIterator[Message]:
    """Iterate over the posts of every public channel with a hashtag or matching a search.

    Newest first. User accounts only. A text ``query`` is a paid search:
    Telegram allows a few for free each day, then answers with an error.
    Results are fetched 100 at a time as you iterate. New in oxigram, past
    Pyrogram 2.0.106.

    Args:
        hashtag: The hashtag to look for, with or without ``#``.
        limit: How many posts to yield at most. ``0``, the default, yields all
            of them.
        query: The text to search for, instead of a hashtag.

    Yields:
        The matching posts, newest first.

    Raises:
        ValueError: When neither ``hashtag`` nor ``query`` is given.

    Example:
        ```python
        async for post in app.search_posts("telegram", limit=20):
            print(post.chat.title, post.text)
        ```
    """
    if not hashtag and not query:
        raise ValueError("give a hashtag or a query")
    tag = hashtag.lstrip("#") if hashtag else None
    total = abs(limit) or (1 << 31) - 1
    current = 0
    offset_rate = 0
    offset_chat_id: int | None = None
    offset_id = 0
    while True:
        page = await self._call(
            self._require_client().search_posts,
            tag,
            query if not tag else None,
            offset_rate,
            offset_chat_id,
            offset_id,
            min(100, total - current),
        )
        messages = [await Message._parse(self, data, replies=0) for data in page["messages"]]
        if not messages:
            return
        for message in messages:
            yield message
            current += 1
            if current >= total:
                return
        last = messages[-1]
        if last.id is None or last.chat is None or last.chat.id is None:
            return
        offset_rate = page.get("next_rate") or datetime_to_timestamp(last.date) or 0
        offset_chat_id, offset_id = last.chat.id, last.id
