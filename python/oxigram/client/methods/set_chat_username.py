"""`Client.set_chat_username` — set the public username of a supergroup or channel."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def set_chat_username(self: Client, chat_id: int | str, username: str | None) -> bool:
    """Set or remove the public username of a supergroup or channel.

    A chat with a username is public; removing it makes the chat private.

    Args:
        chat_id: The supergroup or channel: a numeric chat id or a username
            (with or without ``@``).
        username: The new username, without ``@``. ``None`` (or an empty
            string) removes it.

    Returns:
        ``True`` on success.

    Raises:
        ValueError: When ``chat_id`` is a user or a basic group.

    Example:
        ```python
        await app.set_chat_username(chat_id, "my_public_group")

        # Make it private
        await app.set_chat_username(chat_id, None)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    return bool(
        await self._call(self._require_client().set_chat_username, resolved, username or "")
    )
