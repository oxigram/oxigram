"""`Client.leave_chat` — leave a group or channel."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def leave_chat(self: Client, chat_id: int | str, delete: bool = False) -> bool:
    """Leave a group, supergroup or channel.

    Args:
        chat_id: The group, supergroup or channel: a numeric chat id or a
            username (with or without ``@``).
        delete: For a basic group, also delete the dialog from your chat list.
            Ignored for supergroups and channels.

    Returns:
        ``True`` on success.

    Raises:
        ValueError: When ``chat_id`` is a user.

    Example:
        ```python
        await app.leave_chat(chat_id)

        await app.leave_chat(chat_id, delete=True)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(self._require_client().leave_chat, resolved, delete)
    return True
