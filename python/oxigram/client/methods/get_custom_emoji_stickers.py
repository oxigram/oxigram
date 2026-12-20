"""`Client.get_custom_emoji_stickers` — the stickers behind custom emoji."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import Sticker

if TYPE_CHECKING:
    from .. import Client


async def get_custom_emoji_stickers(self: Client, custom_emoji_ids: list[int]) -> list[Sticker]:
    """Get the stickers behind custom emoji.

    Args:
        custom_emoji_ids: The custom emoji ids, as the
            :attr:`~oxigram.types.MessageEntity.custom_emoji_id` of custom emoji
            entities carries them.

    Returns:
        The stickers of the custom emoji, with the name of their sticker set
        looked up.

    Example:
        ```python
        ids = [e.custom_emoji_id for e in message.entities or [] if e.custom_emoji_id]
        stickers = await app.get_custom_emoji_stickers(ids)
        ```
    """
    payload = await self._call(
        self._require_client().get_custom_emoji_stickers, list(custom_emoji_ids)
    )
    stickers = [Sticker(**data) for data in payload]
    for sticker in stickers:
        await sticker._resolve_set_name(self)
    return stickers
