"""`Client.set_custom_emoji_sticker_set_thumbnail` — pick a custom emoji
set's thumbnail."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def set_custom_emoji_sticker_set_thumbnail(
    self: Client, name: str, custom_emoji_id: int | str | None = None
) -> bool:
    """Make one of a custom emoji set's emoji its thumbnail, or drop the
    thumbnail.

    Bots only, for custom emoji sets the bot made. New in oxigram, past
    Pyrogram 2.0.106.

    Args:
        name: The set's short name.
        custom_emoji_id: The id of the custom emoji to show, from the set.
            Left out, the thumbnail is dropped and the set shows its first
            custom emoji.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.set_custom_emoji_sticker_set_thumbnail("emoji_by_my_bot", 5368324170671202286)
        ```
    """
    emoji_id = int(custom_emoji_id) if custom_emoji_id else None
    return bool(
        await self._call(
            self._require_client().set_custom_emoji_sticker_set_thumbnail, name, emoji_id
        )
    )
