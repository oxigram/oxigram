"""`Client.edit_inline_caption` — edit the caption of an inline-mode message."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...enums import ParseMode
    from ...types import InlineKeyboardMarkup
    from .. import Client


async def edit_inline_caption(
    self: Client,
    inline_message_id: str,
    caption: str,
    parse_mode: ParseMode | None = None,
    reply_markup: InlineKeyboardMarkup | None = None,
    *,
    show_caption_above_media: bool | None = None,
) -> bool:
    """Edit the caption of a media message sent through inline mode (bots
    only)."""
    return await self.edit_inline_text(
        inline_message_id,
        caption,
        parse_mode=parse_mode,
        reply_markup=reply_markup,
        show_caption_above_media=show_caption_above_media,
    )
