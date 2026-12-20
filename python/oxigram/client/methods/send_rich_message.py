"""`Client.send_rich_message` — send a rich message, built from blocks."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from ...types import Message
from ...types.reply_keyboard import ReplyMarkup

if TYPE_CHECKING:
    from ...types import (
        EphemeralMessageParameters,
        InputRichMessage,
        ReplyParameters,
        SuggestedPostParameters,
    )
    from .. import Client


async def send_rich_message(
    self: Client,
    chat_id: int | str,
    rich_message: InputRichMessage,
    *,
    disable_notification: bool | None = None,
    reply_to_message_id: int | None = None,
    schedule_date: datetime | None = None,
    protect_content: bool | None = None,
    reply_markup: ReplyMarkup | None = None,
    message_thread_id: int | None = None,
    reply_parameters: ReplyParameters | None = None,
    message_effect_id: int | None = None,
    business_connection_id: str | None = None,
    allow_paid_broadcast: bool | None = None,
    paid_message_star_count: int | None = None,
    direct_messages_topic_id: int | None = None,
    suggested_post_parameters: SuggestedPostParameters | None = None,
    ephemeral_message_parameters: EphemeralMessageParameters | None = None,
) -> Message:
    """Send a rich message: text structured in blocks, with headings, lists,
    tables, media, quotations, formulas and more.

    The message is given as Markdown or HTML, which Telegram parses in its
    rich dialects, or as blocks (see :class:`~oxigram.types.InputRichMessage`).
    The files its media blocks and ``tg://`` links name are uploaded first; a
    message with media needs the right to send it to the chat. To stream a
    reply while it's being generated, see
    :meth:`Client.send_rich_message_draft`. New in oxigram, past Pyrogram
    2.0.106.

    Args:
        chat_id: The chat to send to: a numeric chat id, a username (with or
            without ``@``), or ``"me"`` / ``"self"`` for your own Saved Messages.
        rich_message: The message to send.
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
        The sent message; its :attr:`~oxigram.types.Message.rich_message` holds
        the blocks Telegram built.

    Raises:
        ValueError: When the message has not exactly one of ``markdown``,
            ``html`` and ``blocks``, when a media block holds media of another
            kind, or when both ``reply_to_message_id`` and ``reply_parameters``
            are given.
        TypeError: When ``rich_message`` isn't an
            :class:`~oxigram.types.InputRichMessage`.

    Example:
        ```python
        from oxigram.types import (
            InputMediaPhoto,
            InputRichBlockParagraph,
            InputRichBlockPhoto,
            InputRichBlockSectionHeading,
            InputRichMessage,
            RichTextBold,
        )

        await app.send_rich_message(
            chat_id, InputRichMessage(markdown="## Done\\n\\n- [x] tests\\n- [ ] docs")
        )

        await app.send_rich_message(
            chat_id,
            InputRichMessage(
                blocks=[
                    InputRichBlockSectionHeading("Trip", size=1),
                    InputRichBlockParagraph(["We went ", RichTextBold("far"), "."]),
                    InputRichBlockPhoto(InputMediaPhoto("beach.jpg")),
                ]
            ),
        )
        ```
    """
    native, media = await self._rich_message(rich_message)
    return await self._send(
        self._require_client().send_rich_message,
        chat_id,
        native,
        media or None,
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
            disable_notification=disable_notification,
            schedule_date=schedule_date,
            protect_content=protect_content,
        ),
        await self._reply_markup(reply_markup),
    )
