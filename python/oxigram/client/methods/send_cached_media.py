"""`Client.send_cached_media` — send any cached media by ``file_id``."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from ...enums import ParseMode
from ...types import Message, MessageEntity
from ...types.reply_keyboard import ReplyMarkup
from ...utils import datetime_to_timestamp

if TYPE_CHECKING:
    from ...types import ReplyParameters
    from .. import Client


async def send_cached_media(
    self: Client,
    chat_id: int | str,
    file_id: str,
    caption: str = "",
    parse_mode: ParseMode | None = None,
    caption_entities: list[MessageEntity] | None = None,
    disable_notification: bool | None = None,
    reply_to_message_id: int | None = None,
    schedule_date: datetime | None = None,
    protect_content: bool | None = None,
    reply_markup: ReplyMarkup | None = None,
    *,
    message_thread_id: int | None = None,
    reply_parameters: ReplyParameters | None = None,
    message_effect_id: int | None = None,
    show_caption_above_media: bool | None = None,
) -> Message:
    """Send any media stored on the Telegram servers using a ``file_id``.

    Returns the sent Message.

    This convenience method works with any valid ``file_id`` only: it does
    the same as calling the relevant method for sending media using a
    ``file_id``, saving the hassle of using the correct method for the
    media the ``file_id`` is pointing to.
    """
    caption, entities_json = await self._parse_text_entities(
        caption or "", parse_mode, caption_entities
    )
    return await self._send(
        self._require_client().send_cached_media,
        chat_id,
        file_id,
        caption,
        entities_json,
        bool(disable_notification),
        datetime_to_timestamp(schedule_date),
        bool(protect_content),
        await self._send_options_json(
            reply_to_message_id,
            message_thread_id,
            reply_parameters,
            message_effect_id=message_effect_id,
            show_caption_above_media=show_caption_above_media,
        ),
        await self._reply_markup_json(reply_markup),
    )
