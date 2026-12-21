"""`Client.unpin_all_chat_messages` — unpin every message of a chat or topic."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def unpin_all_chat_messages(
    self: Client, chat_id: int | str, *, message_thread_id: int | None = None
) -> bool:
    """Unpin every pinned message in a chat, or in one of its forum topics.

    In groups you need the right to pin messages.

    Args:
        chat_id: The chat to unpin in: a numeric chat id, a username (with or
            without ``@``), or ``"me"`` / ``"self"`` for your own Saved Messages.
        message_thread_id: The forum topic to unpin in, by the id of its
            first message. ``None`` unpins in the whole chat. New in oxigram,
            past Pyrogram 2.0.106.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.unpin_all_chat_messages(chat_id)

        # only in one forum topic
        await app.unpin_all_chat_messages(chat_id, message_thread_id=topic_id)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(self._require_client().unpin_all_chat_messages, resolved, message_thread_id)
    return True
