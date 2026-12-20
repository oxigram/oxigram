"""`Client.edit_ephemeral_message_media` — replace the media of an ephemeral message."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import InputMedia, InputMediaLivePhoto
from ._inputs import _normalize_media_input, _normalize_thumb

if TYPE_CHECKING:
    from ...types import InlineKeyboardMarkup
    from .. import Client


async def edit_ephemeral_message_media(
    self: Client,
    chat_id: int | str,
    receiver_user_id: int | str,
    ephemeral_message_id: int,
    media: InputMedia,
    reply_markup: InlineKeyboardMarkup | None = None,
) -> bool:
    """Replace the media of an ephemeral message, one only its receiver and
    the bot see.

    The receiver may not see the edit, especially while offline. Bots only.
    New in oxigram, past Pyrogram 2.0.106.

    Args:
        chat_id: The chat the message is in: a numeric chat id or a username (with or
            without ``@``).
        receiver_user_id: The user who received the message: a numeric user id or a
            username (with or without ``@``) (:attr:`~oxigram.types.Message.receiver_user`).
        ephemeral_message_id: The message's
            :attr:`~oxigram.types.Message.ephemeral_message_id`.
        media: The new media, as any of the descriptors
            :meth:`Client.edit_message_media` takes, such as an
            :class:`~oxigram.types.InputMediaPhoto`. Its ``caption`` replaces the
            message's caption: ``None`` keeps the current one, and ``""`` (the
            descriptors' default) clears it.
        reply_markup: An inline keyboard to attach to the message.

    Returns:
        ``True`` on success.

    Raises:
        TypeError: When ``media.media`` is a file object opened in text mode.

    Example:
        ```python
        from oxigram.types import InputMediaPhoto

        await app.edit_ephemeral_message_media(
            chat_id, user_id, message.ephemeral_message_id, InputMediaPhoto("photo.jpg")
        )
        ```
    """
    meta = media._to_native_meta()
    live_video = None
    if isinstance(media, InputMediaLivePhoto):
        # the still photo is the new media; its video rides beside it
        live_video, _ = _normalize_media_input(media.media, None, "live photo")
        value, name = _normalize_media_input(media.photo, None, "photo")
    else:
        value, name = _normalize_media_input(media.media, None, "media")
    if name is not None:
        meta["file_name"] = name

    # `None` keeps the message's caption, so it must not be parsed at all.
    caption = media.caption
    parsed_entities = None
    if caption is not None:
        caption, parsed_entities = await self._parse_text_entities(
            caption, media.parse_mode, media.caption_entities
        )

    return bool(
        await self._call(
            self._require_client().edit_ephemeral_message_media,
            await self._resolve_chat_id(chat_id),
            await self._resolve_chat_id(receiver_user_id),
            ephemeral_message_id,
            value,
            meta,
            _normalize_thumb(getattr(media, "thumb", None)),
            caption,
            parsed_entities,
            await self._reply_markup(reply_markup),
            _normalize_thumb(getattr(media, "cover", None)),
            live_video,
        )
    )
