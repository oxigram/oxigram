"""`Client.approve_chat_join_request` — approve a request to join a chat."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def approve_chat_join_request(self: Client, chat_id: int | str, user_id: int | str) -> bool:
    """Approve a user's request to join a chat.

    The user becomes a member. You need to be an administrator allowed to
    invite users.

    Args:
        chat_id: The group, supergroup or channel: a numeric chat id or a
            username (with or without ``@``).
        user_id: The user who asked to join: a numeric user id or a
            username (with or without ``@``).

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.approve_chat_join_request(chat_id, user_id)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    user = await self._resolve_chat_id(user_id)
    await self._call(self._require_client().hide_chat_join_request, resolved, user, True)
    return True
