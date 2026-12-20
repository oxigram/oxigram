"""`Client.set_gift_resale_price` — put a unique gift up for sale."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def set_gift_resale_price(
    self: Client, owned_gift_id: str, resale_star_count: int | None = None
) -> bool:
    """Put a unique gift you own up for sale, change its price, or take it off sale.

    User accounts only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        owned_gift_id: The unique gift, as
            :attr:`~oxigram.types.OwnedGiftUnique.owned_gift_id` holds it (see
            :meth:`Client.get_chat_gifts`).
        resale_star_count: Its price in Telegram Stars. ``None`` (or ``0``),
            the default, takes it off sale.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.set_gift_resale_price(gift.owned_gift_id, 5000)
        ```
    """
    return bool(
        await self._call(
            self._require_client().set_gift_resale_price, owned_gift_id, resale_star_count or 0
        )
    )
