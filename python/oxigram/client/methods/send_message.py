"""`Client.send_message` — send a text message."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from ...enums import ParseMode
from ...types import Message, MessageEntity
from ...types.reply_keyboard import ReplyMarkup

if TYPE_CHECKING:
    from ...types import (
        EphemeralMessageParameters,
        LinkPreviewOptions,
        ReplyParameters,
        SuggestedPostParameters,
    )
    from .. import Client


async def send_message(
    self: Client,
    chat_id: int | str,
    text: str,
    parse_mode: ParseMode | None = None,
    entities: list[MessageEntity] | None = None,
    disable_web_page_preview: bool | None = None,
    disable_notification: bool | None = None,
    reply_to_message_id: int | None = None,
    schedule_date: datetime | None = None,
    protect_content: bool | None = None,
    reply_markup: ReplyMarkup | None = None,
    *,
    message_thread_id: int | None = None,
    reply_parameters: ReplyParameters | None = None,
    message_effect_id: int | None = None,
    link_preview_options: LinkPreviewOptions | None = None,
    business_connection_id: str | None = None,
    allow_paid_broadcast: bool | None = None,
    paid_message_star_count: int | None = None,
    direct_messages_topic_id: int | None = None,
    suggested_post_parameters: SuggestedPostParameters | None = None,
    ephemeral_message_parameters: EphemeralMessageParameters | None = None,
) -> Message:
    """Send a text message.

    The text is parsed with ``parse_mode``: the default parses Markdown and
    HTML together, as Pyrogram does. Links in the text get a preview unless it
    is turned off.

    Args:
        chat_id: The chat to send to: a numeric chat id, a username (with or
            without ``@``), or ``"me"`` / ``"self"`` for your own Saved Messages.
        text: The message text, 1-4096 characters after parsing.
        parse_mode: How to parse ``text``; :attr:`~oxigram.enums.ParseMode.DEFAULT`
            (Markdown and HTML) unless :meth:`Client.set_parse_mode` changed it.
        entities: Formatting entities to send with ``text``, instead of
            parsing it. ``text`` is then sent verbatim.
        disable_web_page_preview: Send no link preview. Can't be combined
            with ``link_preview_options``.
        disable_notification: Deliver the message silently: recipients get a
            notification with no sound.
        reply_to_message_id: The id of a message in the same chat to reply to.
            Can't be combined with ``reply_parameters``.
        schedule_date: When to send the message, instead of now. Telegram
            holds it in the chat's scheduled messages until then.
        protect_content: Keep the message from being forwarded or saved.
        reply_markup: An inline keyboard, a custom reply keyboard, or an
            instruction to remove the reply keyboard or force a reply.
        message_thread_id: The forum topic to send to, by the id of its
            first message.
        reply_parameters: What to reply to, when ``reply_to_message_id`` is not
            enough: a message in another chat, or a quote of part of it.
        message_effect_id: The id of a message effect (an animation played
            when the message is shown), in private chats only.
        link_preview_options: Which link to preview and how: its size, and
            whether it goes above the text.
        business_connection_id: The id of the business connection to send the message
            through, on behalf of the business account it connects; bots only. A
            business message's :attr:`~oxigram.types.Message.business_connection_id`
            names it.
        allow_paid_broadcast: Pay to send the message past the broadcast limit of 30
            messages a second, 0.1 Telegram Stars a message from the bot's balance; bots
            only.
        paid_message_star_count: The Telegram Stars to pay for sending the message, in a
            chat that charges for messages
            (:attr:`~oxigram.types.Chat.paid_message_star_count`); user accounts only.
        direct_messages_topic_id: The topic of a channel's direct messages chat to send
            to, by the id of the user it is with
            (:attr:`~oxigram.types.DirectMessagesTopic.topic_id`). The channel's admins
            must name one there.
        suggested_post_parameters: Send the message as a post suggested to the channel,
            on these terms; in a channel's direct messages chat only.
        ephemeral_message_parameters: Send the message as an ephemeral one, which only
            its receiver and the bot see, as these parameters say: to a user, or in
            answer to a callback query; bots only. The sent message has no ``id``:
            its :attr:`~oxigram.types.Message.ephemeral_message_id` addresses it.

    Returns:
        The sent message.

    Raises:
        ValueError: When both ``reply_to_message_id`` and ``reply_parameters``
            are given, or both ``disable_web_page_preview`` and
            ``link_preview_options``.

    Example:
        ```python
        await app.send_message("me", "Hello from **oxigram**!")

        # Reply to a message, with a button under the reply
        await app.send_message(
            message.chat.id,
            "Pick one",
            reply_to_message_id=message.id,
            reply_markup=InlineKeyboardMarkup(
                [[InlineKeyboardButton("Docs", url="https://oxigram.dev/docs/")]]
            ),
        )
        ```
    """
    message, parsed_entities = await self._parse_text_entities(text, parse_mode, entities)
    link_preview, above_text, web_page = self._link_preview(
        message, parsed_entities, disable_web_page_preview, link_preview_options
    )
    return await self._send(
        self._require_client().send_message,
        chat_id,
        message,
        await self._send_options(
            reply_to_message_id,
            message_thread_id,
            reply_parameters,
            message_effect_id=message_effect_id,
            business_connection_id=business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            direct_messages_topic_id=direct_messages_topic_id,
            suggested_post_parameters=suggested_post_parameters,
            ephemeral_message_parameters=ephemeral_message_parameters,
            invert_media=above_text,
            disable_notification=disable_notification,
            schedule_date=schedule_date,
            protect_content=protect_content,
        ),
        link_preview,
        await self._reply_markup(reply_markup),
        parsed_entities,
        web_page,
    )
