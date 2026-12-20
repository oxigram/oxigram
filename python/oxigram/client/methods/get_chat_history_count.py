"""`Client.get_chat_history_count` — the number of messages in a chat."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def get_chat_history_count(self: Client, chat_id: int | str) -> int:
    """Get the number of messages in a chat.

    The number is the total Telegram reports when asked for one message of the
    chat's history. When its reply carries no total, the number of messages in
    that one-message page is returned instead, as in Pyrogram.

    Args:
        chat_id: The chat to count: a numeric chat id, a username (with or
            without ``@``), or ``"me"`` / ``"self"`` for your own Saved Messages.

    Returns:
        The number of messages in the chat.

    Example:
        ```python
        count = await app.get_chat_history_count("me")
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    return int(await self._call(self._require_client().get_chat_history_count, resolved))
