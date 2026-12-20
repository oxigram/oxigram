"""`Client.delete_user_history` — delete every message a user sent in a supergroup."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def delete_user_history(self: Client, chat_id: int | str, user_id: int | str) -> bool:
    """Delete every message a user sent in a supergroup.

    You need the right to delete messages.

    Args:
        chat_id: The supergroup: a numeric chat id or a username (with or
            without ``@``).
        user_id: The user whose messages to delete: a numeric user id or a
            username (with or without ``@``).

    Returns:
        ``True`` if any message was deleted, ``False`` if there was none.

    Raises:
        ValueError: When ``chat_id`` is a user or a basic group.

    Example:
        ```python
        await app.delete_user_history(chat_id, user_id)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    resolved_user = await self._resolve_chat_id(user_id)
    return bool(
        await self._call(self._require_client().delete_user_history, resolved, resolved_user)
    )
