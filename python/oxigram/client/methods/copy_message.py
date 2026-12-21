"""`Client.copy_message` — send a copy of a message, without the forward
header."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from ...enums import ParseMode

if TYPE_CHECKING:
    from ...types import Message, MessageEntity, ReplyParameters, SuggestedPostParameters
    from .. import Client


async def copy_message(
    self: Client,
    chat_id: int | str,
    from_chat_id: int | str,
    message_id: int,
    caption: str | None = None,
    parse_mode: ParseMode | None = None,
    caption_entities: list[MessageEntity] | None = None,
    disable_notification: bool | None = None,
    reply_to_message_id: int | None = None,
    schedule_date: datetime | None = None,
    protect_content: bool | None = None,
    reply_markup: Any = object,
    *,
    message_thread_id: int | None = None,
    reply_parameters: ReplyParameters | None = None,
    allow_paid_broadcast: bool | None = None,
    paid_message_star_count: int | None = None,
    direct_messages_topic_id: int | None = None,
    suggested_post_parameters: SuggestedPostParameters | None = None,
    message_effect_id: int | None = None,
    video_start_timestamp: int | None = None,
) -> Message | None:
    """Send a copy of a message, without the forward header.

    The message is fetched from ``from_chat_id`` and sent anew to ``chat_id``
    with the same text or media, as :meth:`~oxigram.types.Message.copy` does.
    Service and empty messages, and game messages when you are a user account,
    can't be copied: a warning is logged and ``None`` returned, as in Pyrogram.

    Args:
        chat_id: The chat to send the copy to: a numeric chat id, a username
            (with or without ``@``), or ``"me"`` / ``"self"`` for your own Saved
            Messages.
        from_chat_id: The chat the message is in, in the same forms as
            ``chat_id``.
        message_id: The id of the message to copy.
        caption: A new caption for a media message. ``None`` keeps the original
            caption with its formatting.
        parse_mode: How to parse ``caption``; :attr:`~oxigram.enums.ParseMode.DEFAULT`
            (Markdown and HTML) unless :meth:`Client.set_parse_mode` changed it.
        caption_entities: Formatting entities to send with ``caption``, instead
            of parsing it. ``caption`` is then sent verbatim.
        disable_notification: Deliver the message silently: recipients get a
            notification with no sound.
        reply_to_message_id: The id of a message in the same chat to reply to.
            Can't be combined with ``reply_parameters``.
        schedule_date: When to send the message, instead of now. Telegram holds
            it in the chat's scheduled messages until then.
        protect_content: Keep the message from being forwarded or saved.
        reply_markup: An inline keyboard, a custom reply keyboard, or an
            instruction to remove the reply keyboard or force a reply. Left out,
            the original message's keyboard is copied (by the ``pyrogram`` and
            ``hydrogram`` shims' clients too, the copy goes without one, as in
            Pyrogram); ``None`` sends the copy without one.
        message_thread_id: The forum topic to send to, by the id of its first
            message.
        reply_parameters: What to reply to, when ``reply_to_message_id`` is not
            enough: a message in another chat, or a quote of part of it.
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
        message_effect_id: The id of a message effect (an animation played when the
            message is shown), in private chats only.
        video_start_timestamp: Where a copied video starts playing, in seconds from its
            beginning.

    Returns:
        The sent copy, or ``None`` if the message can't be copied.

    Raises:
        ValueError: When the message holds media that can't be copied.

    Example:
        ```python
        await app.copy_message("me", chat_id, message.id)

        # Copy a photo with a different caption
        await app.copy_message("me", chat_id, message.id, caption="Copied")
        ```
    """
    if reply_markup is object and self._legacy:
        reply_markup = None  # Pyrogram's copy_message drops the keyboard
    fetched: Any = await self.get_messages(from_chat_id, message_id)
    message: Message = fetched
    return await message.copy(
        chat_id,
        caption=caption,
        parse_mode=parse_mode,
        caption_entities=caption_entities,
        disable_notification=disable_notification,
        reply_to_message_id=reply_to_message_id,
        message_thread_id=message_thread_id,
        reply_parameters=reply_parameters,
        allow_paid_broadcast=allow_paid_broadcast,
        paid_message_star_count=paid_message_star_count,
        direct_messages_topic_id=direct_messages_topic_id,
        suggested_post_parameters=suggested_post_parameters,
        message_effect_id=message_effect_id,
        video_start_timestamp=video_start_timestamp,
        schedule_date=schedule_date,
        protect_content=protect_content,
        reply_markup=reply_markup,
    )
