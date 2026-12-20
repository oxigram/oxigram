"""`Client.send_media_group` — send a group of photos or videos as an album."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from ...types import Message
from ._inputs import _normalize_media_input, _normalize_thumb

if TYPE_CHECKING:
    from ...types import ReplyParameters
    from .. import Client

# An animation is not a valid album member.
_GROUP_KINDS = ("photo", "live_photo", "video", "audio", "document")


async def send_media_group(
    self: Client,
    chat_id: int | str,
    media: list[Any],
    disable_notification: bool | None = None,
    reply_to_message_id: int | None = None,
    schedule_date: datetime | None = None,
    protect_content: bool | None = None,
    *,
    message_thread_id: int | None = None,
    reply_parameters: ReplyParameters | None = None,
    message_effect_id: int | None = None,
    business_connection_id: str | None = None,
    allow_paid_broadcast: bool | None = None,
    paid_message_star_count: int | None = None,
    direct_messages_topic_id: int | None = None,
) -> list[Message]:
    """Send photos, videos, audios or documents together as an album.

    An album holds 2 to 10 items; Telegram enforces the count. Photos and
    videos can be mixed, while audios and documents only form albums of
    their own kind. Each item's ``media`` accepts the same forms as the
    single-media senders (a local path, an HTTP(S) URL, a ``file_id``, raw
    bytes or a binary file object), and its caption is parsed with its own
    ``parse_mode``. An item sent by ``file_id`` loses its ``has_spoiler``.

    Args:
        chat_id: The chat to send to: a numeric chat id, a username (with or
            without ``@``), or ``"me"`` / ``"self"`` for your own Saved Messages.
        media: The album's items, in order: :class:`~oxigram.types.InputMediaPhoto`,
            :class:`~oxigram.types.InputMediaLivePhoto` (past Pyrogram 2.0.106),
            :class:`~oxigram.types.InputMediaVideo`,
            :class:`~oxigram.types.InputMediaAudio` and
            :class:`~oxigram.types.InputMediaDocument` objects. If any of them
            sets ``show_caption_above_media``, it applies to the whole album.
        disable_notification: Deliver the messages silently: recipients get a
            notification with no sound.
        reply_to_message_id: The id of a message in the same chat to reply to.
            Can't be combined with ``reply_parameters``.
        schedule_date: When to send the album, instead of now. Telegram holds
            it in the chat's scheduled messages until then.
        protect_content: Keep the messages from being forwarded or saved.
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
        allow_paid_broadcast: Pay to send the messages past the broadcast limit of 30
            messages a second, 0.1 Telegram Stars a message from the bot's balance; bots
            only.
        paid_message_star_count: The Telegram Stars to pay for sending the messages, in
            total, in a chat that charges for messages
            (:attr:`~oxigram.types.Chat.paid_message_star_count`); user accounts only.
        direct_messages_topic_id: The topic of a channel's direct messages chat to send
            to, by the id of the user it is with
            (:attr:`~oxigram.types.DirectMessagesTopic.topic_id`). The channel's admins
            must name one there.

    Returns:
        The sent messages, one per item, in order.

    Raises:
        ValueError: When an item isn't one of the four accepted types (an
            :class:`~oxigram.types.InputMediaAnimation` can't be in an album),
            when an item's ``media`` is a string that is neither an existing
            file, an HTTP(S) URL nor a valid ``file_id`` of its kind, or when
            both ``reply_to_message_id`` and ``reply_parameters`` are given.
        TypeError: When an item's ``media`` or ``thumb`` is a file object
            opened in text mode.

    Example:
        ```python
        from oxigram.types import InputMediaPhoto, InputMediaVideo

        await app.send_media_group(
            "me",
            [
                InputMediaPhoto("photo1.jpg", caption="Our trip"),
                InputMediaPhoto("photo2.jpg"),
                InputMediaVideo("video.mp4"),
            ],
        )
        ```
    """
    items: list[tuple[Any, Any | None, dict[str, Any]]] = []
    covers: list[Any] = []
    live_videos: list[Any] = []
    for descriptor in media:
        kind = getattr(descriptor, "_kind", "")
        if kind not in _GROUP_KINDS:
            raise ValueError(
                f"{type(descriptor).__name__} is not a supported type for send_media_group"
            )
        live_video = None
        if kind == "live_photo":
            # the still photo is the item's media; its video rides beside it
            live_video, _ = _normalize_media_input(descriptor.media, None, "live photo")
            value, file_name = _normalize_media_input(descriptor.photo, None, "photo")
        else:
            value, file_name = _normalize_media_input(descriptor.media, None, kind)
        live_videos.append(live_video)
        thumb = _normalize_thumb(getattr(descriptor, "thumb", None))
        caption, parsed_entities = await self._parse_text_entities(
            descriptor.caption or "", descriptor.parse_mode, descriptor.caption_entities
        )
        meta = {
            **descriptor._to_native_meta(),
            "file_name": file_name,
            "caption": caption,
            "entities": parsed_entities,
        }
        items.append((value, thumb, meta))
        covers.append(_normalize_thumb(getattr(descriptor, "cover", None)))

    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().send_media_group,
        resolved,
        items,
        await self._send_options(
            reply_to_message_id,
            message_thread_id,
            reply_parameters,
            message_effect_id=message_effect_id,
            business_connection_id=business_connection_id,
            allow_paid_broadcast=allow_paid_broadcast,
            paid_message_star_count=paid_message_star_count,
            direct_messages_topic_id=direct_messages_topic_id,
            # one flag for the whole album
            invert_media=any(getattr(item, "show_caption_above_media", None) for item in media),
            disable_notification=disable_notification,
            schedule_date=schedule_date,
            protect_content=protect_content,
        ),
        # past Pyrogram 2.0.106: only sent when a video has a cover
        covers if any(cover is not None for cover in covers) else None,
        live_videos if any(video is not None for video in live_videos) else None,
    )
    return [await Message._parse(self, message) for message in payload]
