"""`Client.hide_chat_stories` — hide a chat's stories."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def hide_chat_stories(self: Client, chat_id: int | str) -> bool:
    """Hide a chat's stories.

    The chat's stories move out of the story list into the hidden ones (see
    :meth:`Client.get_all_stories` with ``hidden``). Undo with
    :meth:`Client.show_chat_stories`.

    Args:
        chat_id: The user or channel whose stories to hide: a numeric chat id
            or a username (with or without ``@``).

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.hide_chat_stories("username")
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    return bool(await self._call(self._require_client().toggle_peer_stories_hidden, resolved, True))
