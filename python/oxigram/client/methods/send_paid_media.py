"""`Client.send_paid_media` — send photos and videos users pay to see."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from ...types import InputPaidMediaLivePhoto, InputPaidMediaPhoto, InputPaidMediaVideo, Message
from ...types.reply_keyboard import ReplyMarkup
from ._inputs import _normalize_media_input, _normalize_thumb

if TYPE_CHECKING:
    from ...enums import ParseMode
    from ...types import MessageEntity, ReplyParameters, SuggestedPostParameters
    from .. import Client


async def send_paid_media(
    self: Client,
    chat_id: int | str,
    star_count: int,
    media: list[InputPaidMediaPhoto | InputPaidMediaLivePhoto | InputPaidMediaVideo],
    caption: str = "",
    parse_mode: ParseMode | None = None,
    caption_entities: list[MessageEntity] | None = None,
    *,
    show_caption_above_media: bool | None = None,
    payload: str | None = None,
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
) -> Message:
    """Send photos and videos that users pay Telegram Stars to see.

    Until they pay, users see the media blurred. In a channel the Stars go
    to the channel, elsewhere to the bot; a bot that gives a ``payload`` gets a
    :class:`~oxigram.types.PaidMediaPurchased` update for each purchase. Each
    item's ``media`` accepts the same forms as the single-media senders (a
    local path, an HTTP(S) URL, a ``file_id``, raw bytes or a binary file
    object). New in oxigram, past Pyrogram 2.0.106.

    Args:
        chat_id: The chat to send to: a numeric chat id, a username (with or
            without ``@``), or ``"me"`` / ``"self"`` for your own Saved Messages.
        star_count: The Telegram Stars a user pays to see the media, 1 to
            25000.
        media: The photos and videos, up to 10:
            :class:`~oxigram.types.InputPaidMediaPhoto`,
            :class:`~oxigram.types.InputPaidMediaLivePhoto` and
            :class:`~oxigram.types.InputPaidMediaVideo` objects.
        caption: A caption for the media, up to 1024 characters after parsing.
        parse_mode: How to parse ``caption``; :attr:`~oxigram.enums.ParseMode.DEFAULT`
            (Markdown and HTML) unless :meth:`Client.set_parse_mode` changed it.
        caption_entities: Formatting entities to send with ``caption``, instead
            of parsing it. ``caption`` is then sent verbatim.
        show_caption_above_media: Show the caption above the media instead of
            below it.
        payload: Data of your own, up to 128 bytes, that each purchase's
            :class:`~oxigram.types.PaidMediaPurchased` carries back; bots only.
            Users never see it.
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

    Returns:
        The sent message; its :attr:`~oxigram.types.Message.paid_media`
        describes the media.

    Raises:
        ValueError: When an item isn't an
            :class:`~oxigram.types.InputPaidMediaPhoto`,
            :class:`~oxigram.types.InputPaidMediaLivePhoto` or
            :class:`~oxigram.types.InputPaidMediaVideo`, when an item's
            ``media`` is a string that is neither an existing file, an HTTP(S)
            URL nor a valid ``file_id`` of its kind, or when both
            ``reply_to_message_id`` and ``reply_parameters`` are given.
        TypeError: When an item's ``media`` or ``thumbnail`` is a file object
            opened in text mode.

    Example:
        ```python
        from oxigram.types import InputPaidMediaPhoto, InputPaidMediaVideo

        await app.send_paid_media(
            chat_id,
            50,
            [InputPaidMediaPhoto("photo.jpg"), InputPaidMediaVideo("video.mp4")],
            caption="Behind the scenes",
        )
        ```
    """
    items: list[tuple[Any, Any | None, dict[str, Any]]] = []
    covers: list[Any] = []
    live_videos: list[Any] = []
    for item in media:
        if not isinstance(
            item, (InputPaidMediaPhoto, InputPaidMediaLivePhoto, InputPaidMediaVideo)
        ):
            raise ValueError(f"{type(item).__name__} is not a supported type for send_paid_media")
        if isinstance(item, InputPaidMediaLivePhoto):
            # the still photo is the item's media; its video rides beside it
            live_video, _ = _normalize_media_input(item.media, None, "live photo")
            value, file_name = _normalize_media_input(item.photo, None, "photo")
        else:
            live_video = None
            value, file_name = _normalize_media_input(item.media, None, item._kind)
        live_videos.append(live_video)
        video = item if isinstance(item, InputPaidMediaVideo) else None
        thumb = _normalize_thumb(video.thumbnail if video is not None else None)
        items.append((value, thumb, {**item._to_native_meta(), "file_name": file_name}))
        covers.append(_normalize_thumb(video.cover if video is not None else None))

    text, entities = await self._parse_text_entities(caption or "", parse_mode, caption_entities)
    return await self._send(
        self._require_client().send_paid_media,
        chat_id,
        star_count,
        items,
        text,
        entities,
        payload,
        await self._send_options(
            reply_to_message_id,
            message_thread_id,
            reply_parameters,
            message_effect_id=message_effect_id,
            invert_media=show_caption_above_media,
            business_connection_id=business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            direct_messages_topic_id=direct_messages_topic_id,
            suggested_post_parameters=suggested_post_parameters,
            disable_notification=disable_notification,
            schedule_date=schedule_date,
            protect_content=protect_content,
        ),
        await self._reply_markup(reply_markup),
        # only sent when a video has a cover
        covers if any(cover is not None for cover in covers) else None,
        live_videos if any(video is not None for video in live_videos) else None,
    )
