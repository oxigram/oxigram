"""`Client.edit_inline_text` — edit the text of an inline-mode message."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...enums import ParseMode
    from ...types import InlineKeyboardMarkup, LinkPreviewOptions
    from .. import Client


async def edit_inline_text(
    self: Client,
    inline_message_id: str,
    text: str,
    parse_mode: ParseMode | None = None,
    disable_web_page_preview: bool | None = None,
    reply_markup: InlineKeyboardMarkup | None = None,
    *,
    show_caption_above_media: bool | None = None,
    link_preview_options: LinkPreviewOptions | None = None,
) -> bool:
    """Edit the text of a message sent through inline mode (bots only).
    ``show_caption_above_media`` applies when the text is a caption (see
    :meth:`edit_inline_caption`)."""
    message, parsed_entities = await self._parse_text_entities(text, parse_mode, None)
    link_preview, above_text, web_page_json = self._link_preview(
        message, parsed_entities, disable_web_page_preview, link_preview_options
    )
    return await self._call(
        self._require_client().edit_inline_message,
        inline_message_id,
        message,
        parsed_entities,
        link_preview,
        reply_markup_json=await self._reply_markup_json(reply_markup),
        invert_media=bool(show_caption_above_media) or above_text,
        web_page_json=web_page_json,
    )
