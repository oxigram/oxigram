"""`Client.delete_supergroup` — delete a supergroup."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def delete_supergroup(self: Client, chat_id: int | str) -> bool:
    """Delete a supergroup you own.

    The supergroup and its messages are gone for everyone.

    Args:
        chat_id: The supergroup: a numeric chat id or a username (with or
            without ``@``).

    Returns:
        ``True`` on success.

    Raises:
        ValueError: When ``chat_id`` is a user or a basic group.

    Example:
        ```python
        await app.delete_supergroup(-1001234567890)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(self._require_client().delete_channel, resolved)
    return True
