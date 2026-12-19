"""`Client.send_video` — send a video."""

from __future__ import annotations

import json
from datetime import datetime
from typing import TYPE_CHECKING, Any

from ...types import Message
from ...utils import datetime_to_timestamp
from ._inputs import _normalize_media_input, _normalize_thumb

if TYPE_CHECKING:
    from .. import Client


async def send_video(
    self: Client,
    chat_id: int | str,
    video: Any,
    caption: str = "",
    parse_mode: Any | None = None,
    caption_entities: Any | None = None,
    has_spoiler: bool | None = None,
    ttl_seconds: int | None = None,
    duration: int = 0,
    width: int = 0,
    height: int = 0,
    thumb: Any | None = None,
    file_name: str | None = None,
    supports_streaming: bool = True,
    disable_notification: bool | None = None,
    reply_to_message_id: int | None = None,
    schedule_date: datetime | None = None,
    protect_content: bool | None = None,
    reply_markup: Any | None = None,
    progress: Any | None = None,
    progress_args: tuple = (),
) -> Message:
    """Send a video. Returns the sent Message."""
    thumb = _normalize_thumb(thumb)
    video, file_name = _normalize_media_input(video, file_name, "video")
    caption, entities_json = await self._parse_text_entities(
        caption or "", parse_mode, caption_entities
    )
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().send_video,
        resolved,
        video,
        caption,
        entities_json,
        bool(has_spoiler),
        int(ttl_seconds) if ttl_seconds else None,
        float(duration or 0),
        int(width or 0),
        int(height or 0),
        thumb,
        file_name,
        bool(supports_streaming),
        bool(disable_notification),
        datetime_to_timestamp(schedule_date),
        bool(protect_content),
        reply_to_message_id,
        await self._reply_markup_json(reply_markup),
    )
    return await Message._parse(self, json.loads(payload))
