"""`Client.unpin_chat_message` — unpin one message of a chat."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def unpin_chat_message(self: Client, chat_id: int | str, message_id: int = 0) -> bool:
    """Unpin a message in a chat.

    In groups you need the right to pin messages.

    Args:
        chat_id: The chat to unpin in: a numeric chat id, a username (with or
            without ``@``), or ``"me"`` / ``"self"`` for your own Saved Messages.
        message_id: The id of the message to unpin. ``0``, the default, unpins
            the most recently pinned message.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.unpin_chat_message(chat_id, message.id)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(self._require_client().unpin_chat_message, resolved, message_id)
    return True
