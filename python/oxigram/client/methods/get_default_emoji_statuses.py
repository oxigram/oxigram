"""`Client.get_default_emoji_statuses` — Telegram's suggested emoji statuses."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from ...types import EmojiStatus

if TYPE_CHECKING:
    from .. import Client


async def get_default_emoji_statuses(self: Client) -> list[EmojiStatus]:
    """The emoji statuses Telegram suggests (premium accounts)."""
    payload = await self._call(self._require_client().get_default_emoji_statuses)
    return [EmojiStatus(**status) for status in json.loads(payload)]
