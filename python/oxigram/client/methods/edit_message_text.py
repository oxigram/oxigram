"""`Client.edit_message_text` — edit the text of a message."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...enums import ParseMode
from ...types import Message, MessageEntity
from ...types.reply_keyboard import ReplyMarkup

if TYPE_CHECKING:
    from .. import Client


async def edit_message_text(
    self: Client,
    chat_id: int | str,
    message_id: int,
    text: str,
    parse_mode: ParseMode | None = None,
    entities: list[MessageEntity] | None = None,
    disable_web_page_preview: bool | None = None,
    reply_markup: ReplyMarkup | None = None,
) -> Message:
    """Edit the text of a message. Returns the edited Message."""
    message, entities_json = await self._parse_text_entities(text, parse_mode, entities)
    return await self._send(
        self._require_client().edit_message_text,
        chat_id,
        message_id,
        message,
        not disable_web_page_preview,
        await self._reply_markup_json(reply_markup),
        entities_json,
    )
