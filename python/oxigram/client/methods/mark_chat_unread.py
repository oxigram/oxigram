"""`Client.mark_chat_unread` — mark a dialog as unread."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def mark_chat_unread(self: Client, chat_id: int | str) -> bool:
    """Mark a dialog as unread.

    User accounts only.

    Args:
        chat_id: The chat to mark: a numeric chat id, a username (with or
            without ``@``), or ``"me"`` / ``"self"`` for your own Saved Messages.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.mark_chat_unread(chat_id)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    return bool(await self._call(self._require_client().mark_chat_unread, resolved))
