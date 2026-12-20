"""`Client.set_sticker_keywords` — change the search keywords of a sticker."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def set_sticker_keywords(
    self: Client, sticker: str, keywords: list[str] | None = None
) -> bool:
    """Change the search keywords of a sticker of a set the bot made.

    Bots only, for regular and custom emoji sets. New in oxigram, past
    Pyrogram 2.0.106.

    Args:
        sticker: The sticker's ``file_id``.
        keywords: Up to 20 keywords, of 64 characters at most in all. Empty
            or left out, the sticker's keywords are removed.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.set_sticker_keywords(sticker.file_id, ["cat", "meow"])
        ```
    """
    return bool(
        await self._call(
            self._require_client().change_sticker, sticker, keywords=",".join(keywords or [])
        )
    )
