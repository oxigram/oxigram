"""`Client.edit_inline_media` — replace the media of an inline-mode message."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import InputMediaLivePhoto
from ._inputs import _normalize_media_input, _normalize_thumb

if TYPE_CHECKING:
    from ...types import InlineKeyboardMarkup, InputMedia
    from .. import Client


async def edit_inline_media(
    self: Client,
    inline_message_id: str,
    media: InputMedia,
    reply_markup: InlineKeyboardMarkup | None = None,
) -> bool:
    """Replace the media of a message sent through inline mode.

    Bots only.

    Args:
        inline_message_id: The id of the inline message to edit, from the
            callback query or chosen inline result it came with.
        media: The new media, as in :meth:`Client.edit_message_media`: an
            :class:`~oxigram.types.InputMediaAnimation`,
            :class:`~oxigram.types.InputMediaAudio`,
            :class:`~oxigram.types.InputMediaDocument`,
            :class:`~oxigram.types.InputMediaPhoto`,
            :class:`~oxigram.types.InputMediaLivePhoto` (past Pyrogram 2.0.106) or
            :class:`~oxigram.types.InputMediaVideo`. Its ``caption`` replaces the
            message's caption; ``None`` keeps the current one.
        reply_markup: An inline keyboard to attach to the message.

    Returns:
        Whether Telegram applied the edit (``True`` on success).

    Raises:
        TypeError: When ``media.media`` is a file object opened in text mode.

    Example:
        ```python
        from oxigram.types import InputMediaPhoto

        await app.edit_inline_media(
            query.inline_message_id, InputMediaPhoto("https://example.com/photo.jpg")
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
    text, parsed_entities = None, None
    if media.caption is not None:
        text, parsed_entities = await self._parse_text_entities(
            media.caption, media.parse_mode, media.caption_entities
        )
    return await self._call(
        self._require_client().edit_inline_message,
        inline_message_id,
        text,
        parsed_entities,
        media=value,
        media_meta=meta,
        thumb=_normalize_thumb(getattr(media, "thumb", None)),
        reply_markup=await self._reply_markup(reply_markup),
        cover=_normalize_thumb(getattr(media, "cover", None)),
        live_video=live_video,
    )
