"""`Client.set_slow_mode` — set a supergroup's slow-mode delay."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def set_slow_mode(self: Client, chat_id: int | str, seconds: int | None) -> bool:
    """Set the slow mode delay of a supergroup.

    With slow mode on, members must wait between their messages.

    Args:
        chat_id: The supergroup: a numeric chat id or a username (with or
            without ``@``).
        seconds: How many seconds members must wait between messages. ``None``
            or ``0`` turns slow mode off.

    Returns:
        ``True`` on success.

    Raises:
        ValueError: When ``chat_id`` is a user or a basic group.

    Example:
        ```python
        await app.set_slow_mode(chat_id, 30)

        # Turn it off
        await app.set_slow_mode(chat_id, None)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(self._require_client().set_slow_mode, resolved, seconds or 0)
    return True
