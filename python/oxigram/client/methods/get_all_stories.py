"""`Client.get_all_stories` — the stories of every chat the account follows."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import TYPE_CHECKING

from ...types import ChatStories

if TYPE_CHECKING:
    from .. import Client


async def get_all_stories(self: Client, hidden: bool = False) -> AsyncIterator[ChatStories]:
    """Iterate over the chats you follow that have stories up, each with its stories.

    Chats come in the order the story list at the top of Telegram's chat
    list shows them, fetched page by page as you iterate.

    Args:
        hidden: List the chats whose stories you hid instead (see
            :meth:`Client.hide_chat_stories`).

    Yields:
        One :class:`~oxigram.types.ChatStories` per chat: the chat, its
        active stories, and the id of the last one you have seen.

    Example:
        ```python
        async for chat_stories in app.get_all_stories():
            print(chat_stories.chat.id, len(chat_stories.stories))
        ```
    """
    state: str | None = None
    first = True
    while True:
        page = await self._call(
            self._require_client().get_all_stories_page, hidden, not first, state
        )
        for data in page["chats"]:
            yield ChatStories._parse(self, data)
        state, first = page["state"], False
        if not page["has_more"] or not page["chats"]:
            return
