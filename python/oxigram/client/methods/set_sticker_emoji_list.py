"""`Client.set_sticker_emoji_list` — change the emoji of a sticker."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def set_sticker_emoji_list(self: Client, sticker: str, emoji_list: list[str]) -> bool:
    """Change the emoji a sticker of a set the bot made stands for.

    Bots only, for regular and custom emoji sets. New in oxigram, past
    Pyrogram 2.0.106.

    Args:
        sticker: The sticker's ``file_id``.
        emoji_list: The 1 to 20 emoji the sticker stands for.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.set_sticker_emoji_list(sticker.file_id, ["😺", "🐱"])
        ```
    """
    return bool(
        await self._call(self._require_client().change_sticker, sticker, emoji="".join(emoji_list))
    )
