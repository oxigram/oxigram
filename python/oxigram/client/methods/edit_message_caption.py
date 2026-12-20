"""`Client.edit_message_caption` — edit the caption of a media message."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...enums import ParseMode
from ...types import Message, MessageEntity
from ...types.reply_keyboard import ReplyMarkup

if TYPE_CHECKING:
    from .. import Client


async def edit_message_caption(
    self: Client,
    chat_id: int | str,
    message_id: int,
    caption: str,
    parse_mode: ParseMode | None = None,
    caption_entities: list[MessageEntity] | None = None,
    reply_markup: ReplyMarkup | None = None,
    *,
    show_caption_above_media: bool | None = None,
    business_connection_id: str | None = None,
) -> Message:
    """Edit the caption of a media message.

    This is :meth:`Client.edit_message_text` applied to the caption, as in
    Pyrogram: the caption is parsed and sent the same way a text edit is.

    Args:
        chat_id: The chat the message is in: a numeric chat id, a username (with
            or without ``@``), or ``"me"`` / ``"self"`` for your own Saved Messages.
        message_id: The id of the message to edit.
        caption: The new caption.
        parse_mode: How to parse ``caption``; :attr:`~oxigram.enums.ParseMode.DEFAULT`
            (Markdown and HTML) unless :meth:`Client.set_parse_mode` changed it.
        caption_entities: Formatting entities to send with ``caption``, instead
            of parsing it. ``caption`` is then sent verbatim.
        reply_markup: An inline keyboard, a custom reply keyboard, or an
            instruction to remove the reply keyboard or force a reply.
        show_caption_above_media: Show the caption above the media instead of
            below it. Left out, the caption goes below.
        business_connection_id: The id of the business connection to edit the message
            through, when it is a business account's message; bots only. A business
            message's :attr:`~oxigram.types.Message.business_connection_id` names it.

    Returns:
        The edited message.

    Example:
        ```python
        await app.edit_message_caption(chat_id, message.id, "A new caption")
        ```
    """
    return await self.edit_message_text(
        chat_id=chat_id,
        message_id=message_id,
        text=caption,
        parse_mode=parse_mode,
        entities=caption_entities,
        reply_markup=reply_markup,
        show_caption_above_media=show_caption_above_media,
        business_connection_id=business_connection_id,
    )
