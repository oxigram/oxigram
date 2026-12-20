"""`Client.hide_general_forum_topic` — hide a forum's General topic."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client

# The General topic's id.
_GENERAL = 1


async def hide_general_forum_topic(self: Client, chat_id: int | str) -> bool:
    """Hide a forum's General topic from the topic list.

    Hiding the General topic also closes it. Show it again with
    :meth:`Client.unhide_general_forum_topic`.

    New in oxigram: Pyrogram 2.0.106 has no forum topic methods.

    Args:
        chat_id: The forum: a numeric chat id or a username (with or without
            ``@``).

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.hide_general_forum_topic(chat_id)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(self._require_client().edit_forum_topic, resolved, _GENERAL, hidden=True)
    return True
