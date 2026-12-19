"""`Client.send_sticker` — send a static .webp or animated .tgs sticker."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from ...types import Message
from ...types.reply_keyboard import ReplyMarkup
from ...utils import datetime_to_timestamp
from ._inputs import _normalize_media_input

if TYPE_CHECKING:
    from ...types import ReplyParameters
    from .. import Client


async def send_sticker(
    self: Client,
    chat_id: int | str,
    sticker: Any,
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
    """Send a sticker. Returns the sent Message.

    ``sticker`` accepts what Pyrogram does: a local file path
    (``str`` / ``Path``), an HTTP(S) URL (Telegram fetches a .webp from
    the Internet), a sticker ``file_id`` (e.g. ``message.sticker.file_id``),
    or the raw bytes / a binary file object (its ``.name``, if any, names
    the upload).
    """
    sticker, file_name = _normalize_media_input(sticker, None, "sticker")
    return await self._send_upload(
        self._require_client().send_sticker,
        chat_id,
        sticker,
        file_name,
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
