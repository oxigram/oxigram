"""`Client.get_file` — stream a file in chunks (download_media's generator)."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def get_file(
    self: Client,
    file_id: str,
    file_size: int = 0,
    limit: int = 0,
    offset: int = 0,
    chunk_size: int = 524288,
) -> AsyncIterator[bytes]:
    """Iterate over a file's content in chunks of a chosen size.

    The lower-level counterpart of :meth:`Client.download_media`, which uses it
    when following progress: chunks are downloaded as you iterate. Every chunk
    is ``chunk_size`` bytes except possibly the last.
    :meth:`Client.stream_media` does the same with 1 MiB chunks, starting from
    a message.

    Args:
        file_id: The ``file_id`` of the file on Telegram.
        file_size: Accepted for compatibility and not used.
        limit: How many chunks to yield at most. ``0``, the default, yields all
            of them.
        offset: How many chunks to skip from the start.
        chunk_size: The size of each chunk in bytes, 512 KiB by default. It must
            be a power of two from 4096 (4 KiB) to 524288 (512 KiB).

    Yields:
        The file's content, one chunk of bytes at a time.

    Raises:
        OxigramError: When ``chunk_size`` isn't a power of two
            from 4096 to 524288.

    Example:
        ```python
        data = b""
        async for chunk in app.get_file(message.document.file_id):
            data += chunk
        ```
    """
    served = 0
    chunk_offset = offset
    while True:
        chunk = await self._call(
            self._require_client().download_chunk,
            file_id,
            chunk_offset,
            chunk_size,
        )
        if not chunk:
            return
        yield chunk
        served += 1
        chunk_offset += 1
        if len(chunk) < chunk_size:
            return
        if limit and served >= limit:
            return
