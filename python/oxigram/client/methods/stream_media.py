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
    """Iterate over the media of a message in 1 MiB chunks.

    Chunks are downloaded as you iterate, so you can process or forward a large
    file without holding it all in memory. Every chunk is 1 MiB except possibly
    the last.

    Args:
        message: The message whose media to stream, or the ``file_id`` of a file
            on Telegram.
        limit: How many chunks to yield at most. ``0``, the default, yields all
            of them.
        offset: How many chunks to skip from the start. A negative value counts
            from the end (``-1`` yields the last chunk), which needs the file
            size a message carries: it can't be used with a bare ``file_id``.

    Yields:
        The file's content, one chunk of bytes at a time.

    Raises:
        ValueError: When ``message`` holds no downloadable media, or a negative
            ``offset`` is given with a ``file_id``.

    Example:
        ```python
        with open("video.mp4", "wb") as f:
            async for chunk in app.stream_media(message):
                f.write(chunk)

        # Only the first 3 MiB
        async for chunk in app.stream_media(message, limit=3):
            ...
        ```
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
