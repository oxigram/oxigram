"""`Client.export_story_link` — a story's t.me link."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def export_story_link(self: Client, chat_id: int | str, story_id: int) -> str:
    """Get the t.me link of a story.

    Only stories of chats with a public username have a link.

    Args:
        chat_id: The user or channel that posted the story: a numeric chat id,
            a username (with or without ``@``), or ``"me"`` / ``"self"`` for
            your own.
        story_id: The id of the story to link to.

    Returns:
        The story's link.

    Example:
        ```python
        link = await app.export_story_link("username", story_id)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    return await self._call(self._require_client().export_story_link, resolved, story_id)
