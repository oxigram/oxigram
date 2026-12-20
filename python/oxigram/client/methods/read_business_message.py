"""`Client.read_business_message` — mark a business account's message as read."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def read_business_message(
    self: Client, business_connection_id: str, chat_id: int | str, message_id: int
) -> bool:
    """Mark a message a business account received as read, on the account's
    behalf.

    Needs the connection's ``can_read_messages`` right. New in oxigram, past
    Pyrogram 2.0.106.

    Args:
        business_connection_id: The business connection to act through, as
            :attr:`~oxigram.types.BusinessConnection.id` holds it.
        chat_id: The chat the message is in: a numeric chat id or a username
            (with or without ``@``). It must have been active in the last 24
            hours.
        message_id: The message to mark as read, with the ones before it.

    Returns:
        ``True`` on success.

    Example:
        ```python
        @app.on_business_message()
        async def read(client, message):
            await client.read_business_message(
                message.business_connection_id, message.chat.id, message.id
            )
        ```
    """
    return bool(
        await self._call(
            self._require_client().read_business_message,
            business_connection_id,
            await self._resolve_chat_id(chat_id),
            message_id,
        )
    )
