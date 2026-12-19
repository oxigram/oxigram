"""`Client.send_voice` — send a voice note."""

from __future__ import annotations

import json
from datetime import datetime
from typing import TYPE_CHECKING, Any

from ...types import Message
from ...utils import datetime_to_timestamp
from ._inputs import _normalize_media_input

if TYPE_CHECKING:
    from .. import Client


async def send_voice(
    self: Client,
    chat_id: int | str,
    voice: Any,
    caption: str = "",
    parse_mode: Any | None = None,
    caption_entities: Any | None = None,
    duration: int = 0,
    disable_notification: bool | None = None,
    reply_to_message_id: int | None = None,
    schedule_date: datetime | None = None,
    protect_content: bool | None = None,
    reply_markup: Any | None = None,
    progress: Any | None = None,
    progress_args: tuple = (),
) -> Message:
    """Send a voice note. Returns the sent Message."""
    voice, _ = _normalize_media_input(voice, None, "voice")
    caption, entities_json = await self._parse_text_entities(
        caption or "", parse_mode, caption_entities
    )
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().send_voice,
        resolved,
        voice,
        caption,
        entities_json,
        int(duration or 0),
        bool(disable_notification),
        datetime_to_timestamp(schedule_date),
        bool(protect_content),
        reply_to_message_id,
        await self._reply_markup_json(reply_markup),
    )
    return await Message._parse(self, json.loads(payload))
