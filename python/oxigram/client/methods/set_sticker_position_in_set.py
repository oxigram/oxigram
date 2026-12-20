"""`Client.set_sticker_position_in_set` — move a sticker in its set."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def set_sticker_position_in_set(self: Client, sticker: str, position: int) -> bool:
    """Move a sticker of a set the bot made to another place in the set.

    Bots only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        sticker: The sticker's ``file_id``.
        position: The sticker's new place in the set, counted from zero.

    Returns:
        ``True`` on success.

    Example:
        ```python
        sticker = (await app.get_sticker_set("cats_by_my_bot")).stickers[-1]
        await app.set_sticker_position_in_set(sticker.file_id, 0)
        ```
    """
    return bool(
        await self._call(self._require_client().set_sticker_position_in_set, sticker, position)
    )
