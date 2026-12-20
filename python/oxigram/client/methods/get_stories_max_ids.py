"""`Client.get_stories_max_ids` — the latest story of each chat."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def get_stories_max_ids(self: Client, chat_ids: Iterable[int | str]) -> list[int | None]:
    """Get the id of the latest story of each chat.

    Compare an id with :attr:`~oxigram.types.ChatStories.max_read_id` to find
    chats with stories you haven't seen.

    Args:
        chat_ids: The users or channels to check: numeric chat ids or
            usernames (with or without ``@``).

    Returns:
        The id of each chat's latest story, or ``None`` for a chat with no
        stories, in the order asked.

    Example:
        ```python
        ids = await app.get_stories_max_ids(["username", user_id])
        ```
    """
    resolved = [await self._resolve_chat_id(chat_id) for chat_id in chat_ids]
    return list(await self._call(self._require_client().get_stories_max_ids, resolved))
