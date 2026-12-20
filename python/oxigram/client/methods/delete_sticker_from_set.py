"""`Client.delete_sticker_from_set` — remove a sticker from its set."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def delete_sticker_from_set(self: Client, sticker: str) -> bool:
    """Remove a sticker from a set the bot made.

    Bots only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        sticker: The sticker's ``file_id``.

    Returns:
        ``True`` on success.

    Example:
        ```python
        sticker = (await app.get_sticker_set("cats_by_my_bot")).stickers[-1]
        await app.delete_sticker_from_set(sticker.file_id)
        ```
    """
    return bool(await self._call(self._require_client().delete_sticker_from_set, sticker))
