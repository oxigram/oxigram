"""`Client.send_video_note` — send a round video note."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from ...types import Message
from ...types.reply_keyboard import ReplyMarkup
from ...utils import datetime_to_timestamp
from ._inputs import _normalize_media_input, _normalize_thumb

if TYPE_CHECKING:
    from ...types import ReplyParameters
    from .. import Client


async def send_video_note(
    self: Client,
    chat_id: int | str,
    video_note: Any,
    duration: int = 0,
    length: int = 1,
    thumb: Any | None = None,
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
    """Send a video note (round video). Returns the sent Message.

    ``video_note`` accepts a local file path (``str`` / ``Path``), a video
    note ``file_id``, or the raw bytes / a binary file object (its
    ``.name``, if any, names the upload). Sending video notes by a URL is
    unsupported.

    ``length`` is the video's width and height.
    """
    thumb = _normalize_thumb(thumb)
    video_note, file_name = _normalize_media_input(video_note, None, "video_note")
    return await self._send_upload(
        self._require_client().send_video_note,
        chat_id,
        video_note,
        duration or 0,
        length or 0,
        thumb,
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
