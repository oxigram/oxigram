"""`Client.send_message` — send a text message."""

from __future__ import annotations

import json
from datetime import datetime
from typing import TYPE_CHECKING, Any

from ...types import Message, MessageEntity
from ...utils import datetime_to_timestamp

if TYPE_CHECKING:
    from .. import Client


async def send_message(
    self: Client,
    chat_id: int | str,
    text: str,
    parse_mode: Any | None = None,
    entities: list[MessageEntity] | None = None,
    disable_web_page_preview: bool | None = None,
    disable_notification: bool | None = None,
    reply_to_message_id: int | None = None,
    schedule_date: datetime | None = None,
    protect_content: bool | None = None,
    reply_markup: Any | None = None,
) -> Message:
    """Send a text message. Returns the sent Message.

    The Pyrogram dialect parser runs here —
    ``parse_mode=ParseMode.DEFAULT`` parses Markdown *and* HTML together,
    ``MARKDOWN`` is strict Markdown, and ``entities`` overrides both.
    """
    if not isinstance(text, str):
        text = str(text)

    message, entities_json = await self._parse_text_entities(text, parse_mode, entities)
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().send_message,
        resolved,
        message,
        bool(disable_notification),
        datetime_to_timestamp(schedule_date),
        bool(protect_content),
        reply_to_message_id,
        not bool(disable_web_page_preview),
        await self._reply_markup_json(reply_markup),
        entities_json,
    )
    return await Message._parse(self, json.loads(payload))
