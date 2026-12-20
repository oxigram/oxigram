"""`Client.get_unique_gift` — a unique gift by its name."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ... import errors
from ...types import UniqueGift

if TYPE_CHECKING:
    from .. import Client


async def get_unique_gift(self: Client, name: str) -> UniqueGift:
    """Get a unique gift by its name.

    New in oxigram, past Pyrogram 2.0.106.

    Args:
        name: The gift's unique name, as :attr:`~oxigram.types.UniqueGift.name`
            holds it and ``t.me/nft/...`` links end with.

    Returns:
        The gift.

    Raises:
        ~oxigram.errors.OxigramError: When Telegram's reply carries no gift.

    Example:
        ```python
        gift = await app.get_unique_gift("PlushPepe-12")
        print(gift.base_name, gift.number)
        ```
    """
    payload = await self._call(self._require_client().get_unique_gift, name)
    gift = UniqueGift._from_dict(self, payload)
    if gift is None:
        raise errors.OxigramError("Telegram's reply carried no gift")
    return gift
