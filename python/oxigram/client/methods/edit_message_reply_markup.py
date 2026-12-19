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
    """Edit only the inline keyboard of a message (the text, caption and
    media stay as they are). Returns the edited Message."""
    return await self._send(
        self._require_client().edit_message_reply_markup,
        chat_id,
        message_id,
        await self._reply_markup_json(reply_markup),
    )
