"""`Client.edit_message_text` — edit the text of a message."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...enums import ParseMode
from ...types import Message, MessageEntity
from ...types.reply_keyboard import ReplyMarkup

if TYPE_CHECKING:
    from ...types import LinkPreviewOptions
    from .. import Client


async def edit_message_text(
    self: Client,
    chat_id: int | str,
    message_id: int,
    text: str,
    parse_mode: ParseMode | None = None,
    entities: list[MessageEntity] | None = None,
    disable_web_page_preview: bool | None = None,
    reply_markup: ReplyMarkup | None = None,
    *,
    show_caption_above_media: bool | None = None,
    link_preview_options: LinkPreviewOptions | None = None,
) -> Message:
    """Edit the text of a message. Returns the edited Message.

    ``show_caption_above_media`` applies when the text is a caption (see
    :meth:`edit_message_caption`); left out, the caption goes below."""
    message, parsed_entities = await self._parse_text_entities(text, parse_mode, entities)
    link_preview, above_text, web_page_json = self._link_preview(
        message, parsed_entities, disable_web_page_preview, link_preview_options
    )
    return await self._send(
        self._require_client().edit_message_text,
        chat_id,
        message_id,
        message,
        link_preview,
        await self._reply_markup_json(reply_markup),
        parsed_entities,
        bool(show_caption_above_media) or above_text,
        web_page_json,
    )
