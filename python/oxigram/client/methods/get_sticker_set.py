"""`Client.get_sticker_set` — a sticker set and its stickers."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import StickerSet

if TYPE_CHECKING:
    from .. import Client


async def get_sticker_set(self: Client, name: str) -> StickerSet:
    """Get a sticker set by its name.

    New in oxigram, past Pyrogram 2.0.106.

    Args:
        name: The set's short name, the one in its ``t.me/addstickers``
            link (also :attr:`~oxigram.types.Sticker.set_name`).

    Returns:
        The set, with its stickers.

    Example:
        ```python
        sticker_set = await app.get_sticker_set("Animals")
        print(sticker_set.title, len(sticker_set.stickers))
        ```
    """
    data = await self._call(self._require_client().get_sticker_set, name)
    return StickerSet._parse(self, data)
