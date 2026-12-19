"""`Client.send_message` — send a text message."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from ...enums import ParseMode
from ...types import Message, MessageEntity
from ...types.reply_keyboard import ReplyMarkup
from ...utils import datetime_to_timestamp

if TYPE_CHECKING:
    from ...types import LinkPreviewOptions, ReplyParameters
    from .. import Client


async def send_message(
    self: Client,
    chat_id: int | str,
    text: str,
    parse_mode: ParseMode | None = None,
    entities: list[MessageEntity] | None = None,
    disable_web_page_preview: bool | None = None,
    disable_notification: bool | None = None,
    reply_to_message_id: int | None = None,
    schedule_date: datetime | None = None,
    protect_content: bool | None = None,
    reply_markup: ReplyMarkup | None = None,
    *,
    message_thread_id: int | None = None,
    reply_parameters: ReplyParameters | None = None,
    message_effect_id: int | None = None,
    link_preview_options: LinkPreviewOptions | None = None,
) -> Message:
    """Send a text message. Returns the sent Message.

    The Pyrogram dialect parser runs here —
    ``parse_mode=ParseMode.DEFAULT`` parses Markdown *and* HTML together,
    ``MARKDOWN`` is strict Markdown, and ``entities`` overrides both.
    """
    message, entities_json = await self._parse_text_entities(text, parse_mode, entities)
    link_preview, above_text, web_page_json = self._link_preview(
        message, entities_json, disable_web_page_preview, link_preview_options
    )
    return await self._send(
        self._require_client().send_message,
        chat_id,
        message,
        bool(disable_notification),
        datetime_to_timestamp(schedule_date),
        bool(protect_content),
        await self._send_options_json(
            reply_to_message_id,
            message_thread_id,
            reply_parameters,
            message_effect_id=message_effect_id,
            invert_media=above_text,
        ),
        link_preview,
        await self._reply_markup_json(reply_markup),
        entities_json,
        web_page_json,
    )
