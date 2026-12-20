"""`Client.send_photo` — send a photo."""

from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

from ...enums import ParseMode
from ...types import Message, MessageEntity
from ...types.reply_keyboard import ReplyMarkup

if TYPE_CHECKING:
    from ...types import EphemeralMessageParameters, ReplyParameters, SuggestedPostParameters
    from .. import Client


async def send_photo(
    self: Client,
    chat_id: int | str,
    photo: Any,
    caption: str = "",
    parse_mode: ParseMode | None = None,
    caption_entities: list[MessageEntity] | None = None,
    has_spoiler: bool | None = None,
    ttl_seconds: int | None = None,
    disable_notification: bool | None = None,
    reply_to_message_id: int | None = None,
    schedule_date: datetime | None = None,
    protect_content: bool | None = None,
    reply_markup: ReplyMarkup | None = None,
    progress: Any | None = None,
    progress_args: tuple = (),
    *,
    message_thread_id: int | None = None,
    reply_parameters: ReplyParameters | None = None,
    message_effect_id: int | None = None,
    show_caption_above_media: bool | None = None,
    business_connection_id: str | None = None,
    allow_paid_broadcast: bool | None = None,
    paid_message_star_count: int | None = None,
    direct_messages_topic_id: int | None = None,
    suggested_post_parameters: SuggestedPostParameters | None = None,
    ephemeral_message_parameters: EphemeralMessageParameters | None = None,
) -> Message | None:
    """Send a photo.

    Telegram compresses the photo; send it with :meth:`Client.send_document`
    to keep the original file.

    Args:
        chat_id: The chat to send to: a numeric chat id, a username (with or
            without ``@``), or ``"me"`` / ``"self"`` for your own Saved Messages.
        photo: The photo to send, tried in this order: a path to a local file
            (``str`` or ``pathlib.Path``), an HTTP(S) URL for Telegram to
            download, the ``file_id`` of a photo already on Telegram (such as
            ``message.photo.file_id``), or raw bytes or a binary file object
            (its ``.name``, if any, names the upload).
        caption: A caption for the photo.
        parse_mode: How to parse ``caption``; :attr:`~oxigram.enums.ParseMode.DEFAULT`
            (Markdown and HTML) unless :meth:`Client.set_parse_mode` changed it.
        caption_entities: Formatting entities to send with ``caption``, instead
            of parsing it. ``caption`` is then sent verbatim.
        has_spoiler: Cover the photo with a spoiler animation until it's
            tapped.
        ttl_seconds: Make the photo self-destruct this many seconds after the
            recipient opens it.
        disable_notification: Deliver the message silently: recipients get a
            notification with no sound.
        reply_to_message_id: The id of a message in the same chat to reply to.
            Can't be combined with ``reply_parameters``.
        schedule_date: When to send the message, instead of now. Telegram
            holds it in the chat's scheduled messages until then.
        protect_content: Keep the message from being forwarded or saved.
        reply_markup: An inline keyboard, a custom reply keyboard, or an
            instruction to remove the reply keyboard or force a reply.
        progress: A callback to follow the upload, called as
            ``progress(current, total, *progress_args)`` with the bytes sent so
            far and the file's size. It may be a coroutine function. Calling
            :meth:`Client.stop_transmission` in it cancels the upload.
        progress_args: Extra arguments for ``progress``, passed after
            ``current`` and ``total``.
        message_thread_id: The forum topic to send to, by the id of its
            first message.
        reply_parameters: What to reply to, when ``reply_to_message_id`` is not
            enough: a message in another chat, or a quote of part of it.
        message_effect_id: The id of a message effect (an animation played
            when the message is shown), in private chats only.
        show_caption_above_media: Show the caption above the media instead of
            below it.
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
        The sent message, or ``None`` if ``progress`` stopped the upload.

    Raises:
        ValueError: When ``photo`` is a string that is neither an existing
            file, an HTTP(S) URL nor a valid photo ``file_id``, or when both
            ``reply_to_message_id`` and ``reply_parameters`` are given.
        TypeError: When ``photo`` is a file object opened in text mode.

    Example:
        ```python
        # From a local file, with a caption
        await app.send_photo("me", "photo.jpg", caption="Holidays")

        # Send again a photo that is already on Telegram
        await app.send_photo(chat_id, message.photo.file_id)

        # From a URL, hidden behind a spoiler
        await app.send_photo(chat_id, "https://example.com/cat.jpg", has_spoiler=True)
        ```
    """
    file_name: str | None = None
    if isinstance(photo, Path):
        photo = str(photo)
    elif hasattr(photo, "read") and callable(photo.read):
        data = photo.read()
        if not isinstance(data, bytes):
            raise TypeError(f"unsupported photo {photo!r}: must be opened in binary mode")
        name = getattr(photo, "name", None)
        if isinstance(name, str):
            file_name = os.path.basename(name)
        photo = data

    caption, parsed_entities = await self._parse_text_entities(
        caption or "", parse_mode, caption_entities
    )
    return await self._send_upload(
        self._require_client().send_photo,
        chat_id,
        photo,
        file_name,
        caption,
        bool(has_spoiler),
        ttl_seconds or None,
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
            invert_media=show_caption_above_media,
            disable_notification=disable_notification,
            schedule_date=schedule_date,
            protect_content=protect_content,
        ),
        await self._reply_markup(reply_markup),
        parsed_entities,
        progress=progress,
        progress_args=progress_args,
    )
