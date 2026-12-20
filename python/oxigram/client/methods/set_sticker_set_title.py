"""`Client.set_sticker_set_title` — rename a sticker set."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def set_sticker_set_title(self: Client, name: str, title: str) -> bool:
    """Change the title of a sticker set the bot made.

    Bots only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        name: The set's short name.
        title: The set's new title, 1 to 64 characters.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.set_sticker_set_title("cats_by_my_bot", "More cats")
        ```
    """
    return bool(await self._call(self._require_client().set_sticker_set_title, name, title))
