"""`Client.edit_ephemeral_message_reply_markup` — edit the keyboard of an ephemeral message."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...types import InlineKeyboardMarkup
    from .. import Client


async def edit_ephemeral_message_reply_markup(
    self: Client,
    chat_id: int | str,
    receiver_user_id: int | str,
    ephemeral_message_id: int,
    reply_markup: InlineKeyboardMarkup | None = None,
) -> bool:
    """Edit only the inline keyboard of an ephemeral message, one only its
    receiver and the bot see.

    The receiver may not see the edit, especially while offline. Bots only.
    New in oxigram, past Pyrogram 2.0.106.

    Args:
        chat_id: The chat the message is in: a numeric chat id or a username (with or
            without ``@``).
        receiver_user_id: The user who received the message: a numeric user id or a
            username (with or without ``@``) (:attr:`~oxigram.types.Message.receiver_user`).
        ephemeral_message_id: The message's
            :attr:`~oxigram.types.Message.ephemeral_message_id`.
        reply_markup: The new inline keyboard; left out, the keyboard is
            removed.

    Returns:
        ``True`` on success.

    Example:
        ```python
        from oxigram.types import InlineKeyboardButton, InlineKeyboardMarkup

        await app.edit_ephemeral_message_reply_markup(
            chat_id,
            user_id,
            message.ephemeral_message_id,
            InlineKeyboardMarkup([[InlineKeyboardButton("Again", callback_data="again")]]),
        )
        ```
    """
    return bool(
        await self._call(
            self._require_client().edit_ephemeral_message_reply_markup,
            await self._resolve_chat_id(chat_id),
            await self._resolve_chat_id(receiver_user_id),
            ephemeral_message_id,
            await self._reply_markup(reply_markup),
        )
    )
