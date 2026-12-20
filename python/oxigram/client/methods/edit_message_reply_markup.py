"""`Client.edit_message_reply_markup` — swap only the inline keyboard."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import Message
from ...types.reply_keyboard import ReplyMarkup

if TYPE_CHECKING:
    from .. import Client


async def edit_message_reply_markup(
    self: Client,
    chat_id: int | str,
    message_id: int,
    reply_markup: ReplyMarkup | None = None,
) -> Message:
    """Edit only the inline keyboard of a message.

    The text, caption and media of the message stay as they are.

    Args:
        chat_id: The chat the message is in: a numeric chat id, a username (with
            or without ``@``), or ``"me"`` / ``"self"`` for your own Saved Messages.
        message_id: The id of the message to edit.
        reply_markup: The new inline keyboard. ``None`` removes the keyboard.

    Returns:
        The edited message.

    Example:
        ```python
        from oxigram.types import InlineKeyboardButton, InlineKeyboardMarkup

        await app.edit_message_reply_markup(
            chat_id,
            message.id,
            InlineKeyboardMarkup([[InlineKeyboardButton("Done", callback_data="done")]]),
        )

        # Remove the keyboard
        await app.edit_message_reply_markup(chat_id, message.id)
        ```
    """
    return await self._send(
        self._require_client().edit_message_reply_markup,
        chat_id,
        message_id,
        await self._reply_markup(reply_markup),
    )
