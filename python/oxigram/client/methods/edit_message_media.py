"""`Client.edit_message_media` — replace a message's media."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import InputMedia, InputMediaLivePhoto, Message
from ...types.reply_keyboard import ReplyMarkup
from ._inputs import _normalize_media_input, _normalize_thumb

if TYPE_CHECKING:
    from .. import Client


async def edit_message_media(
    self: Client,
    chat_id: int | str,
    message_id: int,
    media: InputMedia,
    reply_markup: ReplyMarkup | None = None,
    file_name: str | None = None,
    *,
    business_connection_id: str | None = None,
) -> Message:
    """Replace the media of a message.

    The new media can be an animation, audio, document, photo or video.

    Args:
        chat_id: The chat the message is in: a numeric chat id, a username (with
            or without ``@``), or ``"me"`` / ``"self"`` for your own Saved Messages.
        message_id: The id of the message to edit.
        media: The new media, as an :class:`~oxigram.types.InputMediaAnimation`,
            :class:`~oxigram.types.InputMediaAudio`,
            :class:`~oxigram.types.InputMediaDocument`,
            :class:`~oxigram.types.InputMediaPhoto`,
            :class:`~oxigram.types.InputMediaLivePhoto` (past Pyrogram 2.0.106) or
            :class:`~oxigram.types.InputMediaVideo`. Its ``media`` takes what the
            send methods take: a local file path, an HTTP(S) URL for Telegram to
            download, the ``file_id`` of a file already on Telegram, or raw bytes
            or a binary file object. Its ``caption`` replaces the message's
            caption: ``None`` keeps the current one, and ``""`` (the descriptors'
            default) clears it.
        reply_markup: An inline keyboard, a custom reply keyboard, or an
            instruction to remove the reply keyboard or force a reply.
        file_name: The name to give an uploaded file. For a binary file object
            it overrides the object's ``.name``.
        business_connection_id: The id of the business connection to edit the message
            through, when it is a business account's message; bots only. A business
            message's :attr:`~oxigram.types.Message.business_connection_id` names it.

    Returns:
        The edited message.

    Raises:
        TypeError: When ``media.media`` is a file object opened in text mode.

    Example:
        ```python
        from oxigram.types import InputMediaPhoto

        await app.edit_message_media(
            chat_id, message.id, InputMediaPhoto("photo.jpg", caption="A new photo")
        )
        ```
    """
    meta = media._to_native_meta()
    live_video = None
    if isinstance(media, InputMediaLivePhoto):
        # the still photo is the new media; its video rides beside it
        live_video, _ = _normalize_media_input(media.media, None, "live photo")
        value, name = _normalize_media_input(media.photo, file_name, "photo")
    else:
        value, name = _normalize_media_input(media.media, file_name, "media")
    if name is not None:
        meta["file_name"] = name

    # `None` keeps the caption of the message being edited — the wire
    # leaves the message text unset — so it must not be parsed at all.
    caption = media.caption
    if caption is None:
        parsed_entities = None
    else:
        caption, parsed_entities = await self._parse_text_entities(
            caption, media.parse_mode, media.caption_entities
        )

    return await self._send(
        self._require_client().edit_message_media,
        chat_id,
        message_id,
        value,
        meta,
        _normalize_thumb(getattr(media, "thumb", None)),
        caption,
        parsed_entities,
        await self._reply_markup(reply_markup),
        business_connection_id,
        _normalize_thumb(getattr(media, "cover", None)),
        live_video,
    )
