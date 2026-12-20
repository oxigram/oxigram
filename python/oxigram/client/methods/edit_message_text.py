"""`Client.edit_message_text` — edit the text of a message."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...enums import ParseMode
from ...types import Message, MessageEntity
from ...types.reply_keyboard import ReplyMarkup

if TYPE_CHECKING:
    from ...types import InputRichMessage, LinkPreviewOptions
    from .. import Client


async def edit_message_text(
    self: Client,
    chat_id: int | str,
    message_id: int,
    text: str | None = None,
    parse_mode: ParseMode | None = None,
    entities: list[MessageEntity] | None = None,
    disable_web_page_preview: bool | None = None,
    reply_markup: ReplyMarkup | None = None,
    *,
    show_caption_above_media: bool | None = None,
    link_preview_options: LinkPreviewOptions | None = None,
    business_connection_id: str | None = None,
    rich_message: InputRichMessage | None = None,
) -> Message:
    """Edit the text of a message.

    The new text is parsed with ``parse_mode``, as in :meth:`Client.send_message`.
    On a media message this edits the caption (see
    :meth:`Client.edit_message_caption`). Links in the text get a preview unless
    it is turned off.

    Args:
        chat_id: The chat the message is in: a numeric chat id, a username (with
            or without ``@``), or ``"me"`` / ``"self"`` for your own Saved Messages.
        message_id: The id of the message to edit.
        text: The new message text. Required unless ``rich_message`` is given.
        parse_mode: How to parse ``text``; :attr:`~oxigram.enums.ParseMode.DEFAULT`
            (Markdown and HTML) unless :meth:`Client.set_parse_mode` changed it.
        entities: Formatting entities to send with ``text``, instead of
            parsing it. ``text`` is then sent verbatim.
        disable_web_page_preview: Show no link preview. Can't be combined with
            ``link_preview_options``.
        reply_markup: An inline keyboard, a custom reply keyboard, or an
            instruction to remove the reply keyboard or force a reply.
        show_caption_above_media: Show the caption above the media instead of
            below it, when the message is a media message. Left out, the caption
            goes below.
        link_preview_options: Which link to preview and how: its size, and
            whether it goes above the text.
        business_connection_id: The id of the business connection to edit the message
            through, when it is a business account's message; bots only. A business
            message's :attr:`~oxigram.types.Message.business_connection_id` names it.
        rich_message: A rich message to put in place of the text (see
            :meth:`Client.send_rich_message`), instead of ``text``. New in
            oxigram, past Pyrogram 2.0.106.

    Returns:
        The edited message.

    Raises:
        ValueError: When both ``disable_web_page_preview`` and
            ``link_preview_options`` are given, or not exactly one of ``text``
            and ``rich_message``.

    Example:
        ```python
        await app.edit_message_text(chat_id, message.id, "New **text**")

        # Edit without a link preview
        await app.edit_message_text(
            chat_id, message.id, "https://oxigram.dev", disable_web_page_preview=True
        )
        ```
    """
    if (text is None) == (rich_message is None):
        raise ValueError("pass text or rich_message")
    rich, rich_media = (None, None)
    if rich_message is not None:
        rich, rich_media = await self._rich_message(rich_message)
    message, parsed_entities = await self._parse_text_entities(text or "", parse_mode, entities)
    link_preview, above_text, web_page = self._link_preview(
        message, parsed_entities, disable_web_page_preview, link_preview_options
    )
    return await self._send(
        self._require_client().edit_message_text,
        chat_id,
        message_id,
        message,
        link_preview,
        await self._reply_markup(reply_markup),
        parsed_entities,
        bool(show_caption_above_media) or above_text,
        web_page,
        business_connection_id,
        rich,
        rich_media or None,
    )
