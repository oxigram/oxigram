"""`Client.delete_chat_photo` — remove the photo of a group or channel."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def delete_chat_photo(self: Client, chat_id: int | str) -> bool:
    """Remove the photo of a group, supergroup or channel.

    You need the right to change the chat's info.

    Args:
        chat_id: The group, supergroup or channel: a numeric chat id or a
            username (with or without ``@``).

    Returns:
        ``True`` on success.

    Raises:
        ValueError: When ``chat_id`` is a user.

    Example:
        ```python
        await app.delete_chat_photo(chat_id)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(self._require_client().delete_chat_photo, resolved)
    return True
