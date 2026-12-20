"""`Client.get_chat_stories` — the stories a chat has up."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ._stories import stories_from

if TYPE_CHECKING:
    from ...types import Story
    from .. import Client


async def get_chat_stories(self: Client, chat_id: int | str) -> list[Story]:
    """Get the stories a user or channel has up right now.

    These are the active stories, the ones that have not expired yet; see
    :meth:`Client.get_pinned_stories` for those kept on the profile.

    Args:
        chat_id: The user or channel whose stories to get: a numeric chat id, a
            username (with or without ``@``), or ``"me"`` / ``"self"`` for your
            own.

    Returns:
        The active stories, oldest first.

    Example:
        ```python
        for story in await app.get_chat_stories("username"):
            print(story.id, story.expire_date)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(self._require_client().get_peer_stories, resolved)
    return stories_from(self, payload)
