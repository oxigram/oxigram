"""`Client.send_audio` — send an audio file."""

from __future__ import annotations

import json
from datetime import datetime
from typing import TYPE_CHECKING, Any

from ...types import Message
from ...utils import datetime_to_timestamp
from ._inputs import _normalize_media_input, _normalize_thumb

if TYPE_CHECKING:
    from .. import Client


async def send_audio(
    self: Client,
    chat_id: int | str,
    audio: Any,
    caption: str = "",
    parse_mode: Any | None = None,
    caption_entities: Any | None = None,
    duration: int = 0,
    performer: str | None = None,
    title: str | None = None,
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
    """Send an audio file. Returns the sent Message."""
    thumb = _normalize_thumb(thumb)
    audio, file_name = _normalize_media_input(audio, file_name, "audio")
    caption, entities_json = await self._parse_text_entities(
        caption or "", parse_mode, caption_entities
    )
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().send_audio,
        resolved,
        audio,
        caption,
        entities_json,
        int(duration or 0),
        performer,
        title,
        thumb,
        file_name,
        bool(disable_notification),
        datetime_to_timestamp(schedule_date),
        bool(protect_content),
        reply_to_message_id,
        await self._reply_markup_json(reply_markup),
    )
    return await Message._parse(self, json.loads(payload))
