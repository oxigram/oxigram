"""`Client.delete_business_messages` — delete a business account's messages."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def delete_business_messages(
    self: Client, business_connection_id: str, message_ids: int | Iterable[int]
) -> bool:
    """Delete messages of a business account's chat, on the account's behalf
    and for everyone.

    Needs the connection's ``can_delete_sent_messages`` right for messages
    the bot sent, or ``can_delete_all_messages`` for any. New in oxigram,
    past Pyrogram 2.0.106.

    Args:
        business_connection_id: The business connection to act through, as
            :attr:`~oxigram.types.BusinessConnection.id` holds it.
        message_ids: The id of the message to delete, or 1-100 ids, all of
            messages in the same chat.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.delete_business_messages(connection_id, [message_id, message_id + 1])
        ```
    """
    ids = [message_ids] if isinstance(message_ids, int) else list(message_ids)
    return bool(
        await self._call(
            self._require_client().delete_business_messages, business_connection_id, ids
        )
    )
