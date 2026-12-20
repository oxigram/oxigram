"""`Client.close_forum_topic` — close a forum topic."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def close_forum_topic(self: Client, chat_id: int | str, message_thread_id: int) -> bool:
    """Close a forum topic.

    In a closed topic only administrators and the topic's creator can post.
    Reopen it with :meth:`Client.reopen_forum_topic`.

    New in oxigram: Pyrogram 2.0.106 has no forum topic methods.

    Args:
        chat_id: The forum: a numeric chat id or a username (with or without
            ``@``).
        message_thread_id: The topic, by the id of its first message. The
            General topic is ``1``.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.close_forum_topic(chat_id, message_thread_id)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(
        self._require_client().edit_forum_topic, resolved, message_thread_id, closed=True
    )
    return True
