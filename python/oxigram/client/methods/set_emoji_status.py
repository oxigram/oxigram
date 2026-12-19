"""`Client.set_emoji_status` — set the account's emoji status."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...types import EmojiStatus
    from .. import Client


async def set_emoji_status(self: Client, emoji_status: EmojiStatus | None = None) -> bool:
    """Set the account's emoji status (premium accounts); ``None`` clears
    it."""
    status = emoji_status._to_dict() if emoji_status is not None else {}
    await self._call(
        self._require_client().set_emoji_status,
        status.get("custom_emoji_id"),
        status.get("until_date"),
    )
    return True
