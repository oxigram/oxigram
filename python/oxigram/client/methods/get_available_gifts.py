"""`Client.get_available_gifts` — the gifts that can be sent."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import Gifts

if TYPE_CHECKING:
    from .. import Client


async def get_available_gifts(self: Client) -> Gifts:
    """Get the regular gifts that can be sent now, to users and channels.

    Gifts that are sold out, that the account already sent as many of as it
    may, that are sold by auction or that are still locked are left out.
    Gifts only Telegram Premium users can send stay, with
    :attr:`~oxigram.types.Gift.is_premium` set: bots can't send them. New in
    oxigram, past Pyrogram 2.0.106.

    Returns:
        The gifts.

    Example:
        ```python
        gifts = await app.get_available_gifts()
        for gift in gifts.gifts:
            print(gift.id, gift.star_count)
        ```
    """
    payload = await self._call(self._require_client().get_available_gifts)
    return Gifts._from_dict(self, payload)
