"""`Client.edit_ephemeral_message_text` — edit the text of an ephemeral message."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...enums import ParseMode
    from ...types import InlineKeyboardMarkup, MessageEntity
    from .. import Client


async def edit_ephemeral_message_text(
    self: Client,
    chat_id: int | str,
    receiver_user_id: int | str,
    ephemeral_message_id: int,
    text: str,
    parse_mode: ParseMode | None = None,
    entities: list[MessageEntity] | None = None,
    reply_markup: InlineKeyboardMarkup | None = None,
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
        text: The new text, 1 to 4096 characters after parsing.
        parse_mode: How to parse ``text``; :attr:`~oxigram.enums.ParseMode.DEFAULT`
            (Markdown and HTML) unless :meth:`Client.set_parse_mode` changed it.
        entities: Formatting entities to send with ``text``, instead of parsing
            it. ``text`` is then sent verbatim.
        reply_markup: An inline keyboard to attach to the message.

    Returns:
        ``True`` on success.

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
    text, parsed_entities = await self._parse_text_entities(text, parse_mode, entities)
    return bool(
        await self._call(
            self._require_client().edit_ephemeral_message_text,
            await self._resolve_chat_id(chat_id),
            await self._resolve_chat_id(receiver_user_id),
            ephemeral_message_id,
            text,
            parsed_entities,
            await self._reply_markup(reply_markup),
        )
    )
