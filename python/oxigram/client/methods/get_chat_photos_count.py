"""`Client.get_chat_photos_count` — how many profile photos a chat has."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def get_chat_photos_count(self: Client, chat_id: int | str) -> int:
    """Count the profile photos of a user, group or channel.

    Args:
        chat_id: The user, group or channel: a numeric id, a username (with or
            without ``@``), or ``"me"`` / ``"self"`` for yourself.

    Returns:
        How many profile photos the user has, or, for a group or channel, how
        many times it changed its photo.

    Example:
        ```python
        count = await app.get_chat_photos_count("me")
        print(f"You have {count} profile photos")
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    return await self._call(self._require_client().get_chat_photos_count, resolved)
