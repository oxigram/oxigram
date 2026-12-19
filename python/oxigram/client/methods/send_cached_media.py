"""`Client.send_cached_media` — send any cached media by ``file_id``."""

from __future__ import annotations

import json
from datetime import datetime
from typing import TYPE_CHECKING, Any

from ...types import Message
from ...utils import datetime_to_timestamp

if TYPE_CHECKING:
    from .. import Client


async def send_cached_media(
    self: Client,
    chat_id: int | str,
    file_id: str,
    caption: str = "",
    parse_mode: Any | None = None,
    caption_entities: Any | None = None,
    disable_notification: bool | None = None,
    reply_to_message_id: int | None = None,
    schedule_date: datetime | None = None,
    protect_content: bool | None = None,
    reply_markup: Any | None = None,
) -> Message:
    """Send any media stored on the Telegram servers using a ``file_id``.

    Returns the sent Message.

    This convenience method works with any valid ``file_id`` only: it does
    the same as calling the relevant method for sending media using a
    ``file_id``, saving the hassle of using the correct method for the
    media the ``file_id`` is pointing to. The kind is the one the
    ``file_id`` decodes to — exactly Pyrogram's contract.
    """
    caption, entities_json = await self._parse_text_entities(
        caption or "", parse_mode, caption_entities
    )
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().send_cached_media,
        resolved,
        file_id,
        caption,
        entities_json,
        bool(disable_notification),
        datetime_to_timestamp(schedule_date),
        bool(protect_content),
        reply_to_message_id,
        await self._reply_markup_json(reply_markup),
    )
    return await Message._parse(self, json.loads(payload))
