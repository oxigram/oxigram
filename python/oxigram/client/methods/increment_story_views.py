"""`Client.increment_story_views` — count views of stories."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def increment_story_views(
    self: Client, chat_id: int | str, story_ids: int | Iterable[int]
) -> bool:
    """Count a view of stories you showed.

    Telegram's apps call this as each story is opened; call it when your
    program shows stories to someone.

    Args:
        chat_id: The user or channel that posted the stories: a numeric chat
            id or a username (with or without ``@``).
        story_ids: The id of a story, or an iterable of ids, to count a view
            of.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.increment_story_views("username", story_id)
        ```
    """
    ids = [story_ids] if isinstance(story_ids, int) else list(story_ids)
    resolved = await self._resolve_chat_id(chat_id)
    return bool(await self._call(self._require_client().increment_story_views, resolved, ids))
