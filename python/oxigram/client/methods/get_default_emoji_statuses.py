"""`Client.get_default_emoji_statuses` — Telegram's suggested emoji statuses."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import EmojiStatus

if TYPE_CHECKING:
    from .. import Client


async def get_default_emoji_statuses(self: Client) -> list[EmojiStatus]:
    """Get the emoji statuses Telegram suggests.

    These are the statuses offered to Telegram Premium accounts by default; set
    one with :meth:`Client.set_emoji_status`.

    Returns:
        The suggested emoji statuses.

    Example:
        ```python
        statuses = await app.get_default_emoji_statuses()
        await app.set_emoji_status(statuses[0])
        ```
    """
    payload = await self._call(self._require_client().get_default_emoji_statuses)
    return [EmojiStatus(**status) for status in payload]
