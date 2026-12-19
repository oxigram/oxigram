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


def _caption(captions: list[str] | str | None, index: int) -> str | None:
    """The new caption of the album's ``index``-th item: a list sets one
    per item, a string only the first; ``None`` keeps the original."""
    if isinstance(captions, list):
        return captions[index] if index < len(captions) and captions[index] else None
    if isinstance(captions, str):
        return captions if index == 0 else None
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
    """Copy the album ``message_id`` belongs to into ``chat_id``.

    Raises:
        ValueError: the message is not part of an album, or the album holds
            media other than photos, videos, audios and documents.
    """
    media: list[InputMedia] = []
    for index, message in enumerate(await self.get_media_group(from_chat_id, message_id)):
        caption = _caption(captions, index)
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
