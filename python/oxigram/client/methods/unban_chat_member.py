"""`Client.unban_chat_member` — unban a member of a chat."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def unban_chat_member(self: Client, chat_id: int | str, user_id: int | str) -> bool:
    """Unban a member of a supergroup or channel.

    The user gets the chat's default permissions back and can join again, but
    is not added back. Basic groups have no bans to lift: the call fails there.
    You need the right to ban users.

    Args:
        chat_id: The supergroup or channel: a numeric chat id or a username
            (with or without ``@``).
        user_id: The user to unban: a numeric user id or a username (with or
            without ``@``).

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.unban_chat_member(chat_id, user_id)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    resolved_user = await self._resolve_chat_id(user_id)
    await self._call(self._require_client().unban_chat_member, resolved, resolved_user)
    return True
