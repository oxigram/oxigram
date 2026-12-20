"""`Client.send_widget` — send a message with an HTML widget."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import Message
from ...types.reply_keyboard import ReplyMarkup

if TYPE_CHECKING:
    from ...enums import ParseMode
    from ...types import MessageEntity, ReplyParameters
    from .. import Client


async def send_widget(
    self: Client,
    chat_id: int | str,
    html: str,
    *,
    width: int | None = None,
    height: int | None = None,
    public_data: str | None = None,
    chat_data: str | None = None,
    caption: str = "",
    parse_mode: ParseMode | None = None,
    caption_entities: list[MessageEntity] | None = None,
    show_caption_above_media: bool | None = None,
    allow_queries: bool | None = None,
    is_shared: bool | None = None,
    disable_notification: bool | None = None,
    protect_content: bool | None = None,
    allow_paid_broadcast: bool | None = None,
    message_effect_id: int | None = None,
    reply_to_message_id: int | None = None,
    reply_parameters: ReplyParameters | None = None,
    message_thread_id: int | None = None,
    reply_markup: ReplyMarkup | None = None,
) -> Message:
    """Send a message with an HTML widget, which runs in the message bubble.

    A widget given ``allow_queries`` sends queries to the bot
    (:meth:`Client.on_widget_query`), and its data can be changed later with
    :meth:`Client.edit_message_widget_data`. A shared widget
    (``is_shared``) can be sent again with :meth:`Client.send_shared_widget`.
    For now, in the production environment, widgets can be sent to private
    chats only, and their messages can't be forwarded. Bots only. New in
    oxigram, past Pyrogram 2.0.106.

    Args:
        chat_id: The chat to send to: a numeric chat id, a username (with or
            without ``@``), or ``"me"`` / ``"self"`` for your own Saved Messages.
        html: The widget's HTML code, 1-32768 bytes, which must not exceed 4096
            bytes when compressed by zlib at its highest level.
        width: The widget's width, in logical pixels, clamped by the app to
            between 200 and the width of the message bubble. Left out, the
            widget takes the bubble's whole width.
        height: The widget's height, in logical pixels, clamped by the app to
            50-600. Left out, the height isn't fixed.
        public_data: The data the widget shows wherever it is shown, 0-1024
            bytes; every message with a shared widget has the same.
        chat_data: The data of the widget in this message, 0-1024 bytes.
        caption: The widget's caption, 0-1024 characters after entities
            parsing.
        parse_mode: How to parse ``caption``; the client's default parse mode
            (Markdown and HTML) unless :meth:`Client.set_parse_mode` changed it.
        caption_entities: Formatting entities to send with ``caption``,
            instead of parsing it.
        show_caption_above_media: Show the caption above the widget instead of
            below it.
        allow_queries: Let the widget send queries to the bot.
        is_shared: Make the widget a shared one, which
            :meth:`Client.send_shared_widget` can send again by the
            :attr:`~oxigram.types.Widget.id` of the sent message's widget.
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
        await app.send_widget(
            chat_id,
            "<button onclick='Telegram.WebApp.close()'>Close</button>",
            height=120,
            caption="A **widget**",
            allow_queries=True,
        )
        ```
    """
    caption, entities = await self._parse_text_entities(caption or "", parse_mode, caption_entities)
    widget = {
        "html": html,
        "width": width,
        "height": height,
        "public_data": public_data,
        "chat_data": chat_data,
        "allow_queries": bool(allow_queries),
        "is_shared": bool(is_shared),
    }
    return await self._send(
        self._require_client().send_widget,
        chat_id,
        widget,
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
