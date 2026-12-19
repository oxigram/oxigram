"""`Client.send_document` — send a document (a file, sent as-is)."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from ...enums import ParseMode
from ...types import Message, MessageEntity
from ...types.reply_keyboard import ReplyMarkup
from ...utils import datetime_to_timestamp
from ._inputs import _normalize_media_input, _normalize_thumb

if TYPE_CHECKING:
    from ...types import ReplyParameters
    from .. import Client


async def send_document(
    self: Client,
    chat_id: int | str,
    document: Any,
    thumb: Any | None = None,
    caption: str = "",
    parse_mode: ParseMode | None = None,
    caption_entities: list[MessageEntity] | None = None,
    file_name: str | None = None,
    force_document: bool | None = None,
    disable_notification: bool | None = None,
    reply_to_message_id: int | None = None,
    schedule_date: datetime | None = None,
    protect_content: bool | None = None,
    reply_markup: ReplyMarkup | None = None,
    progress: Any | None = None,
    progress_args: tuple = (),
    *,
    message_thread_id: int | None = None,
    reply_parameters: ReplyParameters | None = None,
    message_effect_id: int | None = None,
) -> Message | None:
    """Send a document (a file, sent as-is). Returns the sent Message.

    ``document`` accepts what Pyrogram does: a local path, an HTTP(S)
    URL (Telegram fetches it), a document ``file_id``, or a binary
    file object. ``force_document`` stops Telegram from re-rendering
    media (e.g. a photo sent as a compressed file).
    """
    thumb = _normalize_thumb(thumb)
    document, file_name = _normalize_media_input(document, file_name, "document")
    caption, entities_json = await self._parse_text_entities(
        caption or "", parse_mode, caption_entities
    )
    return await self._send_upload(
        self._require_client().send_document,
        chat_id,
        document,
        thumb,
        file_name,
        caption,
        entities_json,
        bool(force_document),
        bool(disable_notification),
        datetime_to_timestamp(schedule_date),
        bool(protect_content),
        await self._send_options_json(
            reply_to_message_id,
            message_thread_id,
            reply_parameters,
            message_effect_id=message_effect_id,
        ),
        await self._reply_markup_json(reply_markup),
        progress=progress,
        progress_args=progress_args,
    )
