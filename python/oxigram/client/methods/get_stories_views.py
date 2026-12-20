"""`Client.get_stories_views` — the current view counts of stories."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

from ...types.story import StoryViews, _views

if TYPE_CHECKING:
    from .. import Client


async def get_stories_views(
    self: Client, chat_id: int | str, story_ids: int | Iterable[int]
) -> list[StoryViews]:
    """Get the current views, forwards and reactions of stories.

    Args:
        chat_id: The chat that posted the stories: ``"me"`` / ``"self"`` for
            your own, or a channel you manage, by numeric chat id or username
            (with or without ``@``).
        story_ids: The id of a story, or an iterable of ids, to get the
            counts of.

    Returns:
        The counts of each story, in the order asked. Stories Telegram sends
        no counts for are left out.

    Example:
        ```python
        for views in await app.get_stories_views("me", [1, 2]):
            print(views.views_count, views.reactions_count)
        ```
    """
    ids = [story_ids] if isinstance(story_ids, int) else list(story_ids)
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(self._require_client().get_stories_views, resolved, ids)
    return [views for data in payload if (views := _views(self, data)) is not None]
