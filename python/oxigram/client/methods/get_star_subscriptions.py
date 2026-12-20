"""`Client.get_star_subscriptions` — your Telegram Stars subscriptions."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import TYPE_CHECKING

from ...types import StarSubscription

if TYPE_CHECKING:
    from .. import Client


async def get_star_subscriptions(
    self: Client, limit: int = 0, *, expiring_only: bool = False
) -> AsyncIterator[StarSubscription]:
    """Iterate over your Telegram Stars subscriptions to channels and bots.

    Subscriptions are fetched a page at a time as you iterate. User
    accounts only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        limit: How many subscriptions to yield at most. ``0``, the default,
            yields all of them.
        expiring_only: Only the subscriptions your balance can't renew.

    Yields:
        The subscriptions.

    Example:
        ```python
        async for subscription in app.get_star_subscriptions():
            print(subscription.chat.title, subscription.star_count, subscription.is_canceled)
        ```
    """
    current = 0
    total = abs(limit) or (1 << 31) - 1
    offset = ""
    while True:
        page = await self._call(
            self._require_client().get_star_subscriptions, offset, expiring_only
        )
        for data in page.get("subscriptions") or []:
            yield StarSubscription._parse(self, data)
            current += 1
            if current >= total:
                return
        offset = page.get("next_offset") or ""
        if not offset:
            return
