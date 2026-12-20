"""`Client.search_gifts_for_resale` — unique gifts their owners sell."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import TYPE_CHECKING

from ...types import GiftForResale

if TYPE_CHECKING:
    from .. import Client


async def search_gifts_for_resale(
    self: Client,
    gift_id: int | str,
    limit: int = 0,
    *,
    sort_by_price: bool = False,
    sort_by_number: bool = False,
) -> AsyncIterator[GiftForResale]:
    """Iterate over the unique gifts upgraded from a regular gift that their
    owners sell, newest listings first.

    Gifts are fetched 100 at a time as you iterate. User accounts only. New
    in oxigram, past Pyrogram 2.0.106.

    Args:
        gift_id: The regular gift, as :attr:`~oxigram.types.Gift.id` or
            :attr:`~oxigram.types.UniqueGift.gift_id` holds it.
        limit: How many gifts to yield at most. ``0``, the default, yields
            all of them.
        sort_by_price: Cheapest first.
        sort_by_number: Lowest :attr:`~oxigram.types.UniqueGift.number`
            first.

    Yields:
        The gifts for sale, with their prices.

    Example:
        ```python
        async for item in app.search_gifts_for_resale(5170145012310081615, 10):
            print(item.gift.name, item.star_count)
        ```
    """
    current = 0
    total = abs(limit) or (1 << 31) - 1
    offset = ""
    while True:
        page = await self._call(
            self._require_client().get_resale_gifts,
            int(gift_id),
            offset,
            min(100, total - current),
            sort_by_price,
            sort_by_number,
        )
        for data in page.get("gifts") or []:
            item = GiftForResale._parse(self, data)
            if item is None:
                continue
            yield item
            current += 1
            if current >= total:
                return
        offset = page.get("next_offset") or ""
        if not offset:
            return
