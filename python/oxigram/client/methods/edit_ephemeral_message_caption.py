"""`Client.edit_ephemeral_message_caption` — edit the caption of an ephemeral message."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...enums import ParseMode
    from ...types import InlineKeyboardMarkup, MessageEntity
    from .. import Client


async def edit_ephemeral_message_caption(
    self: Client,
    chat_id: int | str,
    receiver_user_id: int | str,
    ephemeral_message_id: int,
    caption: str = "",
    parse_mode: ParseMode | None = None,
    caption_entities: list[MessageEntity] | None = None,
    reply_markup: InlineKeyboardMarkup | None = None,
    *,
    show_caption_above_media: bool | None = None,
) -> bool:
    """Edit the caption of an ephemeral media message, one only its receiver
    and the bot see.

    The receiver may not see the edit, especially while offline. Bots only.
    New in oxigram, past Pyrogram 2.0.106.

    Args:
        chat_id: The chat the message is in: a numeric chat id or a username (with or
            without ``@``).
        receiver_user_id: The user who received the message: a numeric user id or a
            username (with or without ``@``) (:attr:`~oxigram.types.Message.receiver_user`).
        ephemeral_message_id: The message's
            :attr:`~oxigram.types.Message.ephemeral_message_id`.
        caption: The new caption, up to 1024 characters after parsing; empty
            removes it.
        parse_mode: How to parse ``caption``; :attr:`~oxigram.enums.ParseMode.DEFAULT`
            (Markdown and HTML) unless :meth:`Client.set_parse_mode` changed it.
        caption_entities: Formatting entities to send with ``caption``, instead
            of parsing it. ``caption`` is then sent verbatim.
        reply_markup: An inline keyboard to attach to the message.
        show_caption_above_media: Show the caption above the media instead of
            below it, for animations, live photos, photos and videos.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.edit_ephemeral_message_caption(
            chat_id, user_id, message.ephemeral_message_id, "A new caption"
        )
        ```
    """
    caption, parsed_entities = await self._parse_text_entities(
        caption or "", parse_mode, caption_entities
    )
    return bool(
        await self._call(
            self._require_client().edit_ephemeral_message_caption,
            await self._resolve_chat_id(chat_id),
            await self._resolve_chat_id(receiver_user_id),
            ephemeral_message_id,
            caption,
            parsed_entities,
            bool(show_caption_above_media),
            await self._reply_markup(reply_markup),
        )
    )
