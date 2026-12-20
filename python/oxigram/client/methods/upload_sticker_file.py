"""`Client.upload_sticker_file` — upload a file for a sticker set."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, BinaryIO

from ...types import File
from ._inputs import _normalize_media_input

if TYPE_CHECKING:
    from .. import Client


async def upload_sticker_file(
    self: Client, user_id: int | str, sticker: str | BinaryIO | Any, sticker_format: str
) -> File:
    """Upload a sticker file, to use it in sticker sets later.

    Bots only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        user_id: The user who will own the set the sticker goes in: a
            numeric user id or a username (with or without ``@``).
        sticker: The file: a local file path, an HTTP(S) URL, or raw bytes or
            a binary file object.
        sticker_format: The file's format: ``"static"`` (a WEBP or PNG
            image), ``"animated"`` (a TGS animation) or ``"video"`` (a WEBM
            video).

    Returns:
        The uploaded file: its ``file_id`` goes in an
        :class:`~oxigram.types.InputSticker`.

    Example:
        ```python
        file = await app.upload_sticker_file(user_id, "cat.webp", "static")
        print(file.file_id)
        ```
    """
    resolved = await self._resolve_chat_id(user_id)
    value, _ = _normalize_media_input(sticker, None, "sticker")
    data = await self._call(
        self._require_client().upload_sticker_file, resolved, value, sticker_format
    )
    return File(**data)
