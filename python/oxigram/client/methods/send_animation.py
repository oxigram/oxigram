"""`Client.send_animation` — send an animation (GIF)."""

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


async def send_animation(
    self: Client,
    chat_id: int | str,
    animation: Any,
    caption: str = "",
    unsave: bool = False,
    parse_mode: ParseMode | None = None,
    caption_entities: list[MessageEntity] | None = None,
    has_spoiler: bool | None = None,
    duration: int = 0,
    width: int = 0,
    height: int = 0,
    thumb: Any | None = None,
    file_name: str | None = None,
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
    """Send an animation (GIF). Returns the sent Message.

    ``unsave=True`` drops the animation from the chat's saved ones, like
    Pyrogram's post-send ``messages.saveGif``.
    """
    thumb = _normalize_thumb(thumb)
    animation, file_name = _normalize_media_input(animation, file_name, "animation")
    caption, entities_json = await self._parse_text_entities(
        caption or "", parse_mode, caption_entities
    )
    return await self._send_upload(
        self._require_client().send_animation,
        chat_id,
        animation,
        caption,
        unsave,
        entities_json,
        bool(has_spoiler),
        duration or 0,
        width or 0,
        height or 0,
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
            show_caption_above_media=show_caption_above_media,
        ),
        await self._reply_markup_json(reply_markup),
        progress=progress,
        progress_args=progress_args,
    )
