"""`Client.edit_message_media` — replace a message's media."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

from ...types import InputMedia, Message
from ._inputs import _normalize_media_input, _normalize_thumb

if TYPE_CHECKING:
    from .. import Client


async def edit_message_media(
    self: Client,
    chat_id: int | str,
    message_id: int,
    media: InputMedia,
    reply_markup: Any | None = None,
    file_name: str | None = None,
) -> Message:
    """Replace a message's animation/audio/document/photo/video.

    ``media`` is one of the :class:`~oxigram.types.InputMedia` descriptors
    (Pyrogram's contract); its ``media`` field accepts the same four input
    kinds every send method does — a local path, an HTTP(S) URL, a
    ``file_id``, or the raw bytes / a binary file object. A caption of
    ``None`` keeps the original (``""`` clears it). Returns the edited
    Message.
    """
    meta = media._to_native_meta()
    value, name = _normalize_media_input(media.media, file_name, "media")
    if name is not None:
        meta["file_name"] = name

    # `None` keeps the caption of the message being edited — the wire
    # leaves the message text unset — so it must not be parsed at all.
    caption = media.caption
    if caption is None:
        entities_json = None
    else:
        caption, entities_json = await self._parse_text_entities(
            caption, media.parse_mode, media.caption_entities
        )

    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().edit_message_media,
        resolved,
        int(message_id),
        value,
        json.dumps(meta),
        _normalize_thumb(getattr(media, "thumb", None)),
        caption,
        self._parse_mode_string(media.parse_mode),
        entities_json,
        self._reply_markup_json(reply_markup),
    )
    return await Message._parse(self, json.loads(payload))
