"""`Client.delete_stories` — delete stories."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def delete_stories(
    self: Client, chat_id: int | str, story_ids: int | Iterable[int]
) -> list[int]:
    """Delete stories.

    Args:
        chat_id: The chat that posted the stories: ``"me"`` / ``"self"`` for
            your own, or a channel you manage, by numeric chat id or username
            (with or without ``@``).
        story_ids: The id of a story, or an iterable of ids, to delete.

    Returns:
        The ids of the stories that were deleted, as a list even for a single
        id.

    Example:
        ```python
        await app.delete_stories("me", story_id)
        await app.delete_stories("me", [1, 2, 3])
        ```
    """
    ids = [story_ids] if isinstance(story_ids, int) else list(story_ids)
    resolved = await self._resolve_chat_id(chat_id)
    return list(await self._call(self._require_client().delete_stories, resolved, ids))
