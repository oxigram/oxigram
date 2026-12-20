"""`Client.get_stories` — stories of a chat, by id."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

from ._stories import stories_from

if TYPE_CHECKING:
    from ...types import Story
    from .. import Client


async def get_stories(
    self: Client, chat_id: int | str, story_ids: int | Iterable[int]
) -> Story | list[Story]:
    """Get stories of a chat by their ids.

    Args:
        chat_id: The user or channel whose stories to get: a numeric chat id, a
            username (with or without ``@``), or ``"me"`` / ``"self"`` for your
            own.
        story_ids: The id of a story, or an iterable of ids, to get.

    Returns:
        The story for a single id, or a list of stories for an iterable. A
        story that no longer exists comes back with is_deleted set. A
        single id Telegram returns nothing for gives an empty list.

    Example:
        ```python
        story = await app.get_stories("username", story_id)

        for story in await app.get_stories("username", [1, 2, 3]):
            print(story.id, story.caption)
        ```
    """
    single = isinstance(story_ids, int)
    ids = [story_ids] if isinstance(story_ids, int) else list(story_ids)
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(self._require_client().get_stories_by_id, resolved, ids)
    stories = stories_from(self, payload)
    return stories[0] if single and stories else stories
