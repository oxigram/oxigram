"""`Client.remove_my_profile_photo` — remove the bot's profile photo."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def remove_my_profile_photo(self: Client) -> bool:
    """Remove the bot's current profile photo; the previous one, if any,
    becomes the current.

    Bots only. New in oxigram, past Pyrogram 2.0.106.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.remove_my_profile_photo()
        ```
    """
    return bool(await self._call(self._require_client().remove_my_profile_photo))
