"""`Client.get_message_read_date` — when a private message was read."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from ...utils import timestamp_to_datetime

if TYPE_CHECKING:
    from .. import Client


async def get_message_read_date(
    self: Client, chat_id: int | str, message_id: int
) -> datetime | None:
    """Get when the other user read a message you sent them.

    Only for private chats, for recent messages, and when the user lets
    others see when they read (Telegram Premium can see it regardless of
    their own setting). User accounts only. New in oxigram, past Pyrogram
    2.0.106.

    Args:
        chat_id: The private chat: a user id or username (with or without
            ``@``).
        message_id: The id of your message.

    Returns:
        When the message was read, in local time.

    Example:
        ```python
        read = await app.get_message_read_date("durov", message.id)
        print(read)
        ```
    """
    date = await self._call(
        self._require_client().get_message_read_date,
        await self._resolve_chat_id(chat_id),
        message_id,
    )
    return timestamp_to_datetime(date)
