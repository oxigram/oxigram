"""`Client.read_chat_history` — mark a chat's messages as read."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def read_chat_history(self: Client, chat_id: int | str, max_id: int = 0) -> bool:
    """Mark the messages of a chat as read.

    Args:
        chat_id: The chat to mark as read: a numeric chat id, a username (with
            or without ``@``), or ``"me"`` / ``"self"`` for your own Saved Messages.
        max_id: The id of the last message to mark as read. ``0``, the default,
            marks every message.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.read_chat_history(chat_id)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(self._require_client().read_chat_history, resolved, max_id)
    return True
