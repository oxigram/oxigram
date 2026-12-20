"""`Client.edit_ephemeral_message_text` — edit the text of an ephemeral message."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...enums import ParseMode
    from ...types import InlineKeyboardMarkup, InputRichMessage, MessageEntity
    from .. import Client


async def edit_ephemeral_message_text(
    self: Client,
    chat_id: int | str,
    receiver_user_id: int | str,
    ephemeral_message_id: int,
    text: str | None = None,
    parse_mode: ParseMode | None = None,
    entities: list[MessageEntity] | None = None,
    reply_markup: InlineKeyboardMarkup | None = None,
    *,
    rich_message: InputRichMessage | None = None,
) -> bool:
    """Edit the text of an ephemeral message, one only its receiver and the bot see.

    The receiver may not see the edit, especially while offline. Bots only.
    New in oxigram, past Pyrogram 2.0.106.

    Args:
        chat_id: The chat the message is in: a numeric chat id or a username (with or
            without ``@``).
        receiver_user_id: The user who received the message: a numeric user id or a
            username (with or without ``@``) (:attr:`~oxigram.types.Message.receiver_user`).
        ephemeral_message_id: The message's
            :attr:`~oxigram.types.Message.ephemeral_message_id`.
        text: The new text, 1 to 4096 characters after parsing. Required unless
            ``rich_message`` is given.
        parse_mode: How to parse ``text``; :attr:`~oxigram.enums.ParseMode.DEFAULT`
            (Markdown and HTML) unless :meth:`Client.set_parse_mode` changed it.
        entities: Formatting entities to send with ``text``, instead of parsing
            it. ``text`` is then sent verbatim.
        reply_markup: An inline keyboard to attach to the message.
        rich_message: A rich message to put in place of the text (see
            :meth:`Client.send_rich_message`), instead of ``text``.

    Returns:
        ``True`` on success.

    Raises:
        ValueError: When not exactly one of ``text`` and ``rich_message`` is
            given.

    Example:
        ```python
        from oxigram.types import EphemeralMessageParameters

        message = await app.send_message(
            chat_id,
            "Working on it…",
            ephemeral_message_parameters=EphemeralMessageParameters(user_id),
        )
        await app.edit_ephemeral_message_text(
            chat_id, user_id, message.ephemeral_message_id, "Done!"
        )
        ```
    """
    if (text is None) == (rich_message is None):
        raise ValueError("pass text or rich_message")
    rich, rich_media = (None, None)
    if rich_message is not None:
        rich, rich_media = await self._rich_message(rich_message)
    text, parsed_entities = await self._parse_text_entities(text or "", parse_mode, entities)
    return bool(
        await self._call(
            self._require_client().edit_ephemeral_message_text,
            await self._resolve_chat_id(chat_id),
            await self._resolve_chat_id(receiver_user_id),
            ephemeral_message_id,
            text,
            parsed_entities,
            await self._reply_markup(reply_markup),
            rich,
            rich_media or None,
        )
    )
