"""`Client.set_administrator_title` — set an administrator's custom title."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def set_administrator_title(
    self: Client, chat_id: int | str, user_id: int | str, title: str
) -> bool:
    """Set the custom title of a supergroup's owner or administrator.

    The title shows next to their name in the group. Their rights are kept as
    they are.

    Args:
        chat_id: The supergroup: a numeric chat id or a username (with or
            without ``@``).
        user_id: The owner or administrator: a numeric user id, a username
            (with or without ``@``), or ``"me"`` / ``"self"`` for yourself.
        title: The custom title.

    Returns:
        ``True`` on success.

    Raises:
        ValueError: When ``chat_id`` is not a supergroup or channel, or the user
            is not its owner or an administrator.

    Example:
        ```python
        await app.set_administrator_title(chat_id, user_id, "Moderator")
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    resolved_user = await self._resolve_chat_id(user_id)
    await self._call(self._require_client().set_administrator_title, resolved, resolved_user, title)
    return True
