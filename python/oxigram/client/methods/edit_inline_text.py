"""`Client.edit_inline_text` — edit the text of an inline-mode message."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...enums import ParseMode
    from ...types import InlineKeyboardMarkup, InputRichMessage, LinkPreviewOptions
    from .. import Client


async def edit_inline_text(
    self: Client,
    inline_message_id: str,
    text: str | None = None,
    parse_mode: ParseMode | None = None,
    disable_web_page_preview: bool | None = None,
    reply_markup: InlineKeyboardMarkup | None = None,
    *,
    show_caption_above_media: bool | None = None,
    link_preview_options: LinkPreviewOptions | None = None,
    rich_message: InputRichMessage | None = None,
) -> bool:
    """Edit the text of a message sent through inline mode.

    Bots only. The new text is parsed with ``parse_mode``, as in
    :meth:`Client.send_message`. On a media message this edits the caption (see
    :meth:`Client.edit_inline_caption`).

    Args:
        inline_message_id: The id of the inline message to edit, from the
            callback query or chosen inline result it came with.
        text: The new message text. Required unless ``rich_message`` is given.
        parse_mode: How to parse ``text``; :attr:`~oxigram.enums.ParseMode.DEFAULT`
            (Markdown and HTML) unless :meth:`Client.set_parse_mode` changed it.
        disable_web_page_preview: Show no link preview. Can't be combined with
            ``link_preview_options``.
        reply_markup: An inline keyboard to attach to the message.
        show_caption_above_media: Show the caption above the media instead of
            below it, when the message is a media message.
        link_preview_options: Which link to preview and how: its size, and
            whether it goes above the text.
        rich_message: A rich message to put in place of the text (see
            :meth:`Client.send_rich_message`), instead of ``text``. New in
            oxigram, past Pyrogram 2.0.106.

    Returns:
        Whether Telegram applied the edit (``True`` on success).

    Raises:
        ValueError: When both ``disable_web_page_preview`` and
            ``link_preview_options`` are given, or not exactly one of ``text``
            and ``rich_message``.

    Example:
        ```python
        @app.on_callback_query()
        async def on_press(client, query):
            if query.inline_message_id:
                await client.edit_inline_text(query.inline_message_id, "Pressed!")
        ```
    """
    if (text is None) == (rich_message is None):
        raise ValueError("pass text or rich_message")
    rich, rich_media = (None, None)
    if rich_message is not None:
        rich, rich_media = await self._rich_message(rich_message)
    message, parsed_entities = await self._parse_text_entities(text or "", parse_mode, None)
    link_preview, above_text, web_page = self._link_preview(
        message, parsed_entities, disable_web_page_preview, link_preview_options
    )
    return await self._call(
        self._require_client().edit_inline_message,
        inline_message_id,
        message,
        parsed_entities,
        link_preview,
        reply_markup=await self._reply_markup(reply_markup),
        invert_media=bool(show_caption_above_media) or above_text,
        web_page=web_page,
        rich_message=rich,
        rich_media=rich_media or None,
    )
