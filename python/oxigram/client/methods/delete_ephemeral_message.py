"""`Client.delete_ephemeral_message` — delete an ephemeral message."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def delete_ephemeral_message(
    self: Client,
    chat_id: int | str,
    receiver_user_id: int | str,
    ephemeral_message_id: int,
) -> bool:
    """Delete an ephemeral message, one only its receiver and the bot see.

    The receiver may not see the deletion, especially while offline. Bots
    only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        chat_id: The chat the message is in: a numeric chat id or a username (with or
            without ``@``).
        receiver_user_id: The user who received the message: a numeric user id or a
            username (with or without ``@``) (:attr:`~oxigram.types.Message.receiver_user`).
        ephemeral_message_id: The message's
            :attr:`~oxigram.types.Message.ephemeral_message_id`.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.delete_ephemeral_message(chat_id, user_id, message.ephemeral_message_id)
        ```
    """
    return bool(
        await self._call(
            self._require_client().delete_ephemeral_message,
            await self._resolve_chat_id(chat_id),
            await self._resolve_chat_id(receiver_user_id),
            ephemeral_message_id,
        )
    )
