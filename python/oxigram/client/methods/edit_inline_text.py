"""`Client.edit_inline_text` — edit the text of an inline-mode message."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...enums import ParseMode
    from ...types import InlineKeyboardMarkup
    from .. import Client


async def edit_inline_text(
    self: Client,
    inline_message_id: str,
    text: str,
    parse_mode: ParseMode | None = None,
    disable_web_page_preview: bool | None = None,
    reply_markup: InlineKeyboardMarkup | None = None,
) -> bool:
    """Edit the text of a message sent through inline mode (bots only)."""
    message, entities_json = await self._parse_text_entities(text, parse_mode, None)
    return await self._call(
        self._require_client().edit_inline_message,
        inline_message_id,
        message,
        entities_json,
        not disable_web_page_preview,
        reply_markup_json=await self._reply_markup_json(reply_markup),
    )
