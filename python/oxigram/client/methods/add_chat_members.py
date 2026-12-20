"""`Client.add_chat_members` — add users to a group or channel."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def add_chat_members(
    self: Client,
    chat_id: int | str,
    user_ids: int | str | Iterable[int | str],
    forward_limit: int = 100,
) -> bool:
    """Add users to a group, supergroup or channel.

    Args:
        chat_id: The group, supergroup or channel: a numeric chat id or a
            username (with or without ``@``).
        user_ids: The user to add, or an iterable of users: each a numeric user
            id or a username (with or without ``@``).
        forward_limit: How many of the latest messages the new members can see,
            in basic groups only. Supergroups and channels ignore it.

    Returns:
        ``True`` on success.

    Raises:
        ValueError: When ``chat_id`` is a user.

    Example:
        ```python
        await app.add_chat_members(chat_id, user_id)

        await app.add_chat_members(chat_id, [user_id, "username"])
        ```
    """
    if isinstance(user_ids, (int, str)):
        user_ids = [user_ids]
    resolved = await self._resolve_chat_id(chat_id)
    users = [await self._resolve_chat_id(user_id) for user_id in user_ids]
    await self._call(self._require_client().add_chat_members, resolved, users, forward_limit)
    return True
