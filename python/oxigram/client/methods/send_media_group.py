"""`Client.send_media_group` — send a group of photos or videos as an album."""

from __future__ import annotations

import json
from datetime import datetime
from typing import TYPE_CHECKING, Any

from ...types import Message
from ...utils import datetime_to_timestamp
from ._inputs import _normalize_media_input, _normalize_thumb

if TYPE_CHECKING:
    from ...types import ReplyParameters
    from .. import Client

# An animation is not a valid album member.
_GROUP_KINDS = ("photo", "video", "audio", "document")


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
) -> list[Message]:
    """Send photos, videos, audios or documents as an album; returns the
    sent Messages.

    ``media`` is a list of :obj:`~oxigram.types.InputMediaPhoto`,
    :obj:`~oxigram.types.InputMediaVideo`, :obj:`~oxigram.types.InputMediaAudio`
    and :obj:`~oxigram.types.InputMediaDocument` (2-10 of them; Telegram
    enforces the count). Each caption parses with its own ``parse_mode``.
    """
    items: list[tuple[Any, Any | None, str]] = []
    for descriptor in media:
        kind = getattr(descriptor, "_kind", "")
        if kind not in _GROUP_KINDS:
            raise ValueError(
                f"{type(descriptor).__name__} is not a supported type for send_media_group"
            )
        value, file_name = _normalize_media_input(descriptor.media, None, kind)
        thumb = _normalize_thumb(getattr(descriptor, "thumb", None))
        caption, entities_json = await self._parse_text_entities(
            descriptor.caption or "", descriptor.parse_mode, descriptor.caption_entities
        )
        meta = {
            **descriptor._to_native_meta(),
            "file_name": file_name,
            "caption": caption,
            "entities_json": entities_json,
        }
        items.append((value, thumb, json.dumps(meta)))

    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().send_media_group,
        resolved,
        items,
        bool(disable_notification),
        datetime_to_timestamp(schedule_date),
        bool(protect_content),
        await self._send_options_json(
            reply_to_message_id,
            message_thread_id,
            reply_parameters,
            message_effect_id=message_effect_id,
            # one flag for the whole album
            show_caption_above_media=any(
                getattr(item, "show_caption_above_media", None) for item in media
            ),
        ),
    )
    return [await Message._parse(self, message) for message in json.loads(payload)]
