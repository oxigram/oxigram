"""`Client.delete_messages` — delete one or more messages."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def delete_messages(
    self: Client,
    chat_id: int | str,
    message_ids: int | Iterable[int],
    revoke: bool = True,
) -> int:
    """Delete one or more messages.

    Args:
        chat_id: The chat the messages are in: a numeric chat id, a username
            (with or without ``@``), or ``"me"`` / ``"self"`` for your own Saved
            Messages.
        message_ids: The id of a message, or an iterable of ids, to delete.
        revoke: Delete the messages for everyone, the default. Turned off, they
            are deleted only for you, which works in private chats and basic
            groups only.

    Returns:
        How many messages were deleted.

    Example:
        ```python
        await app.delete_messages(chat_id, message.id)

        # Several at once, only for yourself
        await app.delete_messages(chat_id, [1, 2, 3], revoke=False)
        ```
    """
    ids = [message_ids] if isinstance(message_ids, int) else list(message_ids)
    resolved = await self._resolve_chat_id(chat_id)
    return await self._call(self._require_client().delete_messages, resolved, ids, revoke)
