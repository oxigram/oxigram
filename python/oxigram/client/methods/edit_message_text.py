"""`Client.edit_message_text` — edit the text of a message."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

from ...types import Message, MessageEntity

if TYPE_CHECKING:
    from .. import Client


async def edit_message_text(
    self: Client,
    chat_id: int | str,
    message_id: int,
    text: str,
    parse_mode: Any | None = None,
    entities: list[MessageEntity] | None = None,
    disable_web_page_preview: bool | None = None,
    reply_markup: Any | None = None,
) -> Message:
    """Edit the text of a message. Returns the edited Message."""
    message, entities_json = await self._parse_text_entities(text, parse_mode, entities)
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().edit_message_text,
        resolved,
        int(message_id),
        message,
        self._parse_mode_string(parse_mode),
        not bool(disable_web_page_preview),
        self._reply_markup_json(reply_markup),
        entities_json,
    )
    return await Message._parse(self, json.loads(payload))
