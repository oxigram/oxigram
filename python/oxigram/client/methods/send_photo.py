"""`Client.send_photo` — send a photo (Pyrogram's four input kinds)."""

from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

from ...types import Message
from ...utils import datetime_to_timestamp

if TYPE_CHECKING:
    from .. import Client


async def send_photo(
    self: Client,
    chat_id: int | str,
    photo: Any,
    caption: str = "",
    parse_mode: Any | None = None,
    caption_entities: Any | None = None,
    has_spoiler: bool | None = None,
    ttl_seconds: int | None = None,
    disable_notification: bool | None = None,
    reply_to_message_id: int | None = None,
    schedule_date: datetime | None = None,
    protect_content: bool | None = None,
    reply_markup: Any | None = None,
) -> Message:
    """Send a photo. Returns the sent Message.

    ``photo`` accepts what Pyrogram does, resolved in its order: a local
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
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().send_photo,
        resolved,
        photo,
        file_name,
        caption,
        bool(has_spoiler),
        int(ttl_seconds) if ttl_seconds else None,
        bool(disable_notification),
        datetime_to_timestamp(schedule_date),
        bool(protect_content),
        reply_to_message_id,
        await self._reply_markup_json(reply_markup),
        entities_json,
    )
    return await Message._parse(self, json.loads(payload))
