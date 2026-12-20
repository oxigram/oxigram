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
    """Edit the caption of a media message sent through inline mode.

    Bots only. This is :meth:`Client.edit_inline_text` applied to the caption.

    Args:
        inline_message_id: The id of the inline message to edit, from the
            callback query or chosen inline result it came with.
        caption: The new caption.
        parse_mode: How to parse ``caption``; :attr:`~oxigram.enums.ParseMode.DEFAULT`
            (Markdown and HTML) unless :meth:`Client.set_parse_mode` changed it.
        reply_markup: An inline keyboard to attach to the message.
        show_caption_above_media: Show the caption above the media instead of
            below it.

    Returns:
        Whether Telegram applied the edit (``True`` on success).

    Example:
        ```python
        await app.edit_inline_caption(query.inline_message_id, "A new caption")
        ```
    """
    return await self.edit_inline_text(
        inline_message_id,
        caption,
        parse_mode=parse_mode,
        reply_markup=reply_markup,
        show_caption_above_media=show_caption_above_media,
    )
