"""`Client.get_common_chats` — the chats shared with a user."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...types import Chat
    from .. import Client


async def get_common_chats(self: Client, user_id: int | str) -> list[Chat]:
    """Get the groups and channels you share with a user.

    Args:
        user_id: The user: a numeric user id or a username (with or without
            ``@``).

    Returns:
        The chats you and the user are both in, at most 100.

    Raises:
        ValueError: When ``user_id`` belongs to a group or channel instead of a
            user.

    Example:
        ```python
        chats = await app.get_common_chats("username")
        for chat in chats:
            print(chat.id, chat.title)
        ```
    """
    resolved = await self._resolve_chat_id(user_id)
    payload = await self._call(self._require_client().get_common_chats, resolved)
    return [self._chat(chat) for chat in payload]
