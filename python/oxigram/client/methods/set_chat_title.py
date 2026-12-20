"""`Client.set_chat_title` — rename a group or channel."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def set_chat_title(self: Client, chat_id: int | str, title: str) -> bool:
    """Change the title of a group, supergroup or channel.

    You need the right to change the chat's info.

    Args:
        chat_id: The group, supergroup or channel: a numeric chat id or a
            username (with or without ``@``).
        title: The new title.

    Returns:
        ``True`` on success.

    Raises:
        ValueError: When ``chat_id`` is a user.

    Example:
        ```python
        await app.set_chat_title(chat_id, "New title")
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(self._require_client().set_chat_title, resolved, title)
    return True
