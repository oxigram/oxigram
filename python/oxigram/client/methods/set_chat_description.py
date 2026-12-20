"""`Client.set_chat_description` — set the description of a group or channel."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def set_chat_description(self: Client, chat_id: int | str, description: str) -> bool:
    """Change the description of a group, supergroup or channel.

    You need the right to change the chat's info.

    Args:
        chat_id: The group, supergroup or channel: a numeric chat id or a
            username (with or without ``@``).
        description: The new description. An empty string removes it.

    Returns:
        ``True`` on success.

    Raises:
        ValueError: When ``chat_id`` is a user.

    Example:
        ```python
        await app.set_chat_description(chat_id, "Talk about oxigram here")
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(self._require_client().set_chat_description, resolved, description)
    return True
