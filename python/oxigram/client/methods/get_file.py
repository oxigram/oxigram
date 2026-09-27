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
    """Stream a file in chunks — the generator counterpart of
    ``download_media`` (Pyrogram's `get_file`): yields up to ``limit``
    chunks, ``offset`` chunks in.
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
