"""`Client.unpin_all_chat_messages` — unpin every message of a chat."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def unpin_all_chat_messages(self: Client, chat_id: int | str) -> bool:
    """Unpin every pinned message in a chat.

    In groups you need the right to pin messages.

    Args:
        chat_id: The chat to unpin in: a numeric chat id, a username (with or
            without ``@``), or ``"me"`` / ``"self"`` for your own Saved Messages.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.unpin_all_chat_messages(chat_id)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(self._require_client().unpin_all_chat_messages, resolved)
    return True
