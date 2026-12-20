"""`Client.send_shared_widget` — send a shared HTML widget again."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import Message
from ...types.reply_keyboard import ReplyMarkup

if TYPE_CHECKING:
    from ...enums import ParseMode
    from ...types import MessageEntity, ReplyParameters
    from .. import Client


async def send_shared_widget(
    self: Client,
    chat_id: int | str,
    widget_id: str,
    *,
    chat_data: str | None = None,
    caption: str = "",
    parse_mode: ParseMode | None = None,
    caption_entities: list[MessageEntity] | None = None,
    show_caption_above_media: bool | None = None,
    disable_notification: bool | None = None,
    protect_content: bool | None = None,
    allow_paid_broadcast: bool | None = None,
    message_effect_id: int | None = None,
    reply_to_message_id: int | None = None,
    reply_parameters: ReplyParameters | None = None,
    message_thread_id: int | None = None,
    reply_markup: ReplyMarkup | None = None,
) -> Message:
    """Send again a shared HTML widget the bot created with
    :meth:`Client.send_widget`.

    Every message with the widget shares its public data, which
    :meth:`Client.edit_shared_widget_data` changes. For now, in the
    production environment, widgets can be sent to private chats only, and
    their messages can't be forwarded. Bots only. New in oxigram, past
    Pyrogram 2.0.106.

    Args:
        chat_id: The chat to send to: a numeric chat id, a username (with or
            without ``@``), or ``"me"`` / ``"self"`` for your own Saved Messages.
        widget_id: The id of the shared widget
            (:attr:`~oxigram.types.Widget.id`).
        chat_data: The data of the widget in this message, 0-1024 bytes.
        caption: The widget's caption, 0-1024 characters after entities
            parsing.
        parse_mode: How to parse ``caption``; the client's default parse mode
            (Markdown and HTML) unless :meth:`Client.set_parse_mode` changed it.
        caption_entities: Formatting entities to send with ``caption``,
            instead of parsing it.
        show_caption_above_media: Show the caption above the widget instead of
            below it.
        disable_notification: Deliver the message silently: recipients get a
            notification with no sound.
        protect_content: Keep the message from being forwarded or saved.
        allow_paid_broadcast: Allow up to 1000 messages per second, past the
            broadcasting limits, for 0.1 Telegram Stars per message, paid from
            the bot's balance.
        message_effect_id: The id of a message effect (an animation played
            when the message is shown), in private chats only.
        reply_to_message_id: The id of a message in the same chat to reply to.
            Can't be combined with ``reply_parameters``.
        reply_parameters: What to reply to, when ``reply_to_message_id`` is not
            enough: a message in another chat, or a quote of part of it.
        message_thread_id: The forum topic to send to, by the id of its
            first message.
        reply_markup: An inline keyboard, a custom reply keyboard, or an
            instruction to remove the reply keyboard or to force a reply.

    Returns:
        The sent message; its :attr:`~oxigram.types.Message.widget` holds the
        widget.

    Raises:
        ValueError: When both ``reply_to_message_id`` and ``reply_parameters``
            are given.

    Example:
        ```python
        sent = await app.send_widget(chat_id, "<p>Score: 0</p>", is_shared=True)
        await app.send_shared_widget(other_chat_id, sent.widget.id, chat_data="{}")
        ```
    """
    caption, entities = await self._parse_text_entities(caption or "", parse_mode, caption_entities)
    return await self._send(
        self._require_client().send_widget,
        chat_id,
        {"widget_id": int(widget_id), "chat_data": chat_data},
        caption,
        entities,
        await self._send_options(
            reply_to_message_id,
            message_thread_id,
            reply_parameters,
            message_effect_id=message_effect_id,
            invert_media=show_caption_above_media,
            allow_paid_broadcast=allow_paid_broadcast,
            disable_notification=disable_notification,
            protect_content=protect_content,
        ),
        await self._reply_markup(reply_markup),
    )
