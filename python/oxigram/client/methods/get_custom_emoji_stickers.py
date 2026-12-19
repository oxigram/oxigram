"""`Client.get_custom_emoji_stickers` — the stickers behind custom emoji."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from ...types import Sticker

if TYPE_CHECKING:
    from .. import Client


async def get_custom_emoji_stickers(self: Client, custom_emoji_ids: list[int]) -> list[Sticker]:
    """The stickers of custom emoji, by the ids custom-emoji entities carry."""
    payload = await self._call(
        self._require_client().get_custom_emoji_stickers, list(custom_emoji_ids)
    )
    stickers = [Sticker(**data) for data in json.loads(payload)]
    for sticker in stickers:
        await sticker._resolve_set_name(self)
    return stickers
