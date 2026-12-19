"""`Client.stream_media` — stream a message's media in 1 MiB chunks."""

from __future__ import annotations

import math
from collections.abc import AsyncIterator
from typing import TYPE_CHECKING, Any

from .download_media import _media_of

if TYPE_CHECKING:
    from ...types import Message
    from .. import Client

# Pyrogram streams 1 MiB chunks; one download request carries at most
# 512 KiB, so each chunk is two requests.
_CHUNK = 1024 * 1024
_PART = 512 * 1024


async def stream_media(
    self: Client, message: Message | str, limit: int = 0, offset: int = 0
) -> AsyncIterator[bytes]:
    """Stream the media of a message (or a ``file_id``) in 1 MiB chunks:
    up to ``limit`` of them (0: all), starting ``offset`` chunks in. A
    negative ``offset`` counts from the end, which needs the file size a
    Message carries.

    Raises:
        ValueError: the message holds no downloadable media, or a negative
            ``offset`` came with a bare file_id.
    """
    media: Any = None
    if isinstance(message, str):
        file_id = message
    else:
        _, media = _media_of(message)
        file_id = media.file_id
    if offset < 0:
        file_size = getattr(media, "file_size", 0) or 0
        if not file_size:
            raise ValueError(
                "Negative offsets are not supported for file ids, pass a Message object instead"
            )
        offset += math.ceil(file_size / _CHUNK)

    download = self._require_client().download_chunk
    served = 0
    index = offset
    while True:
        chunk = await self._call(download, file_id, 2 * index, _PART)
        if not chunk:
            return
        if len(chunk) == _PART:
            chunk += await self._call(download, file_id, 2 * index + 1, _PART)
        yield chunk
        served += 1
        index += 1
        if len(chunk) < _CHUNK or (limit and served >= limit):
            return
