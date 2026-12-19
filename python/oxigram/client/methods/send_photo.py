"""`Client.send_photo` — send a photo."""

from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

from ...enums import ParseMode
from ...types import Message, MessageEntity
from ...types.reply_keyboard import ReplyMarkup
from ...utils import datetime_to_timestamp

if TYPE_CHECKING:
    from ...types import ReplyParameters
    from .. import Client


async def send_photo(
    self: Client,
    chat_id: int | str,
    photo: Any,
    caption: str = "",
    parse_mode: ParseMode | None = None,
    caption_entities: list[MessageEntity] | None = None,
    has_spoiler: bool | None = None,
    ttl_seconds: int | None = None,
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
    show_caption_above_media: bool | None = None,
) -> Message | None:
    """Send a photo. Returns the sent Message, or None when ``progress``
    stops the upload.

    ``photo`` is, in resolution order: a local
    file path (``str`` / ``Path``), an HTTP(S) URL, a photo ``file_id``
    (e.g. ``message.photo.file_id``), or the raw bytes / a binary file
    object (its ``.name``, if any, names the upload).
    """
    file_name: str | None = None
    if isinstance(photo, Path):
        photo = str(photo)
    elif hasattr(photo, "read") and callable(photo.read):
        data = photo.read()
        if not isinstance(data, bytes):
            raise TypeError(f"unsupported photo {photo!r}: must be opened in binary mode")
        name = getattr(photo, "name", None)
        if isinstance(name, str):
            file_name = os.path.basename(name)
        photo = data

    caption, entities_json = await self._parse_text_entities(
        caption or "", parse_mode, caption_entities
    )
    return await self._send_upload(
        self._require_client().send_photo,
        chat_id,
        photo,
        file_name,
        caption,
        bool(has_spoiler),
        ttl_seconds or None,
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
        entities_json,
        progress=progress,
        progress_args=progress_args,
    )
