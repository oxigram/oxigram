"""`Client.edit_message_caption` — edit the caption of a media message."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...enums import ParseMode
from ...types import Message, MessageEntity
from ...types.reply_keyboard import ReplyMarkup

if TYPE_CHECKING:
    from .. import Client


async def edit_message_caption(
    self: Client,
    chat_id: int | str,
    message_id: int,
    caption: str,
    parse_mode: ParseMode | None = None,
    caption_entities: list[MessageEntity] | None = None,
    reply_markup: ReplyMarkup | None = None,
    *,
    show_caption_above_media: bool | None = None,
) -> Message:
    """Edit the caption of a media message. Returns the edited Message.

    The caption travels the same raw path a text edit does — exactly
    Pyrogram's implementation, which is a plain delegation to
    :meth:`edit_message_text`.
    """
    return await self.edit_message_text(
        chat_id=chat_id,
        message_id=message_id,
        text=caption,
        parse_mode=parse_mode,
        entities=caption_entities,
        reply_markup=reply_markup,
        show_caption_above_media=show_caption_above_media,
    )
