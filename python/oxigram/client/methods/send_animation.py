"""`Client.send_animation` — send an animation (GIF)."""

from __future__ import annotations

import json
from datetime import datetime
from typing import TYPE_CHECKING, Any

from ...types import Message
from ...utils import datetime_to_timestamp
from ._inputs import _normalize_media_input, _normalize_thumb

if TYPE_CHECKING:
    from .. import Client


async def send_animation(
    self: Client,
    chat_id: int | str,
    animation: Any,
    caption: str = "",
    unsave: bool = False,
    parse_mode: Any | None = None,
    caption_entities: Any | None = None,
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
    reply_markup: Any | None = None,
    progress: Any | None = None,
    progress_args: tuple = (),
) -> Message:
    """Send an animation (GIF). Returns the sent Message.

    ``unsave=True`` drops the animation from the chat's saved ones, like
    Pyrogram's post-send ``messages.saveGif``.
    """
    thumb = _normalize_thumb(thumb)
    animation, file_name = _normalize_media_input(animation, file_name, "animation")
    caption, entities_json = await self._parse_text_entities(
        caption or "", parse_mode, caption_entities
    )
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().send_animation,
        resolved,
        animation,
        caption,
        bool(unsave),
        entities_json,
        bool(has_spoiler),
        float(duration or 0),
        int(width or 0),
        int(height or 0),
        thumb,
        file_name,
        bool(disable_notification),
        datetime_to_timestamp(schedule_date),
        bool(protect_content),
        reply_to_message_id,
        await self._reply_markup_json(reply_markup),
    )
    return await Message._parse(self, json.loads(payload))
