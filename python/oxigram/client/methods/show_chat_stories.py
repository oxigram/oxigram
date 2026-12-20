"""`Client.show_chat_stories` — show a chat's hidden stories again."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def show_chat_stories(self: Client, chat_id: int | str) -> bool:
    """Show a chat's hidden stories in the story list again.

    Undoes :meth:`Client.hide_chat_stories`.

    Args:
        chat_id: The user or channel whose stories to show: a numeric chat id
            or a username (with or without ``@``).

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.show_chat_stories("username")
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    return bool(
        await self._call(self._require_client().toggle_peer_stories_hidden, resolved, False)
    )
