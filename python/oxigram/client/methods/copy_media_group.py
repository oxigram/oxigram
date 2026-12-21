"""`Client.copy_media_group` — send a copy of an album."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from ...enums import ParseMode
from ...types import (
    InputMedia,
    InputMediaAudio,
    InputMediaDocument,
    InputMediaPhoto,
    InputMediaVideo,
)

if TYPE_CHECKING:
    from ...types import Message, ReplyParameters
    from .. import Client


def _caption(captions: list[str] | str | None, index: int, legacy: bool) -> str | None:
    """The new caption of the album's ``index``-th item: a list sets one
    per item, a string only the first (Pyrogram blanks the others' instead
    of keeping them); ``None`` keeps the original."""
    if isinstance(captions, list):
        return captions[index] if index < len(captions) and captions[index] else None
    if isinstance(captions, str):
        return captions if index == 0 else "" if legacy else None
    return None


async def copy_media_group(
    self: Client,
    chat_id: int | str,
    from_chat_id: int | str,
    message_id: int,
    captions: list[str] | str | None = None,
    disable_notification: bool | None = None,
    reply_to_message_id: int | None = None,
    schedule_date: datetime | None = None,
    *,
    message_thread_id: int | None = None,
    reply_parameters: ReplyParameters | None = None,
) -> list[Message]:
    """Send a copy of an album, without the forward header.

    The album is the one ``message_id`` belongs to (see
    :meth:`Client.get_media_group`), sent anew with
    :meth:`Client.send_media_group`. Only albums of photos, videos, audios and
    documents can be copied.

    Args:
        chat_id: The chat to send the copy to: a numeric chat id, a username
            (with or without ``@``), or ``"me"`` / ``"self"`` for your own Saved
            Messages.
        from_chat_id: The chat the album is in, in the same forms as
            ``chat_id``.
        message_id: The id of any message of the album.
        captions: New captions. A list sets one per item, in order; a missing
            or empty entry keeps that item's original caption. A string sets the
            caption of the first item only (the ``pyrogram`` and ``hydrogram``
            shims' clients remove the other items' captions, as in Pyrogram).
            ``None`` keeps every original caption, with its formatting.
        disable_notification: Deliver the messages silently: recipients get a
            notification with no sound.
        reply_to_message_id: The id of a message in the same chat to reply to.
            Can't be combined with ``reply_parameters``.
        schedule_date: When to send the album, instead of now. Telegram holds it
            in the chat's scheduled messages until then.
        message_thread_id: The forum topic to send to, by the id of its first
            message.
        reply_parameters: What to reply to, when ``reply_to_message_id`` is not
            enough: a message in another chat, or a quote of part of it.

    Returns:
        The sent messages of the copied album.

    Raises:
        ValueError: When ``message_id`` is not positive, the message is not part
            of an album, or the album holds media other than photos, videos,
            audios and documents.

    Example:
        ```python
        await app.copy_media_group("me", chat_id, message.id)

        # New captions for the first two items
        await app.copy_media_group("me", chat_id, message.id, captions=["One", "Two"])
        ```
    """
    media: list[InputMedia] = []
    for index, message in enumerate(await self.get_media_group(from_chat_id, message_id)):
        caption = _caption(captions, index, self._legacy)
        if caption is not None:
            text, parse_mode, entities = caption, None, None
        else:
            text, parse_mode = message.caption or "", ParseMode.DISABLED
            entities = message.caption_entities
        for kind, descriptor in (
            ("photo", InputMediaPhoto),
            ("video", InputMediaVideo),
            ("audio", InputMediaAudio),
            ("document", InputMediaDocument),
        ):
            item = getattr(message, kind)
            if item is not None:
                media.append(descriptor(item.file_id, text, parse_mode, entities))
                break
        else:
            raise ValueError("Message with this type can't be copied.")
    return await self.send_media_group(
        chat_id,
        media,
        disable_notification=disable_notification,
        reply_to_message_id=reply_to_message_id,
        message_thread_id=message_thread_id,
        reply_parameters=reply_parameters,
        schedule_date=schedule_date,
    )
