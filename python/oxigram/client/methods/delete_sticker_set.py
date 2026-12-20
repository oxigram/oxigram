"""`Client.delete_sticker_set` — delete a sticker set."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def delete_sticker_set(self: Client, name: str) -> bool:
    """Delete a sticker set the bot made.

    Bots only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        name: The set's short name.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.delete_sticker_set("cats_by_my_bot")
        ```
    """
    return bool(await self._call(self._require_client().delete_sticker_set, name))
