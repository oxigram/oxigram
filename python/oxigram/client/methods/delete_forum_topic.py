"""`Client.delete_forum_topic` — delete a forum topic and its messages."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def delete_forum_topic(self: Client, chat_id: int | str, message_thread_id: int) -> bool:
    """Delete a forum topic with every message in it.

    The General topic can't be deleted.

    New in oxigram: Pyrogram 2.0.106 has no forum topic methods.

    Args:
        chat_id: The forum: a numeric chat id or a username (with or without
            ``@``).
        message_thread_id: The topic, by the id of its first message.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.delete_forum_topic(chat_id, message_thread_id)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(self._require_client().delete_forum_topic, resolved, message_thread_id)
    return True
