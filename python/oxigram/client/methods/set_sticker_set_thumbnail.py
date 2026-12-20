"""`Client.set_sticker_set_thumbnail` — change a sticker set's thumbnail."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, BinaryIO

from ._inputs import _normalize_media_input

if TYPE_CHECKING:
    from .. import Client


async def set_sticker_set_thumbnail(
    self: Client,
    name: str,
    user_id: int | str,
    format: str,
    thumbnail: str | BinaryIO | Any | None = None,
) -> bool:
    """Change or drop the thumbnail of a regular or mask sticker set the bot
    made.

    Bots only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        name: The set's short name.
        user_id: The set's owner: a numeric user id or a username (with or
            without ``@``).
        format: The thumbnail's format, which must be the set's stickers':
            ``"static"`` (a 100 by 100 pixel WEBP or PNG image), ``"animated"`` (a
            TGS animation) or ``"video"`` (a WEBM video).
        thumbnail: The thumbnail: a ``file_id``, an HTTP(S) URL, a local
            file path, or raw bytes or a binary file object. Left out, the
            thumbnail is dropped and the set shows its first sticker.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.set_sticker_set_thumbnail("cats_by_my_bot", user_id, "static", "thumb.webp")
        ```
    """
    resolved = await self._resolve_chat_id(user_id)
    value = None
    if thumbnail is not None:
        value, _ = _normalize_media_input(thumbnail, None, "thumbnail")
    return bool(
        await self._call(
            self._require_client().set_sticker_set_thumbnail, name, resolved, format, value
        )
    )
