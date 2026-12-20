"""`Client.get_user_gifts` — the gifts a user owns."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import OwnedGifts
from ._gifts import gift_filters, gift_ids, page_limit

if TYPE_CHECKING:
    from .. import Client


async def get_user_gifts(
    self: Client,
    user_id: int | str,
    exclude_unlimited: bool = False,
    exclude_limited_upgradable: bool = False,
    exclude_limited_non_upgradable: bool = False,
    exclude_from_blockchain: bool = False,
    exclude_unique: bool = False,
    sort_by_price: bool = False,
    offset: str = "",
    limit: int = 100,
) -> OwnedGifts:
    """Get a page of the gifts a user owns and shows on their profile.

    New in oxigram, past Pyrogram 2.0.106.

    Args:
        user_id: The user: a numeric user id or a username (with or without
            ``@``).
        exclude_unlimited: Leave out gifts that can be bought any number of
            times.
        exclude_limited_upgradable: Leave out limited gifts that can be
            upgraded to unique ones.
        exclude_limited_non_upgradable: Leave out limited gifts that can't be
            upgraded to unique ones.
        exclude_from_blockchain: Leave out gifts assigned from the TON
            blockchain, which can't be resold or transferred in Telegram.
        exclude_unique: Leave out unique gifts.
        sort_by_price: Sort the gifts by price instead of by the date they
            were sent.
        offset: Where the page starts: the previous page's
            :attr:`~oxigram.types.OwnedGifts.next_offset`, or ``""`` for the
            first page.
        limit: How many gifts to get, 1 to 100.

    Returns:
        The page of gifts.

    Example:
        ```python
        page = await app.get_user_gifts("username")
        for gift in page.gifts:
            print(gift.type, gift.send_date)
        ```
    """
    payload = await self._call(
        self._require_client().get_owned_gifts,
        await self._resolve_chat_id(user_id),
        gift_filters(
            exclude_unsaved=True,
            exclude_unlimited=exclude_unlimited,
            exclude_limited_upgradable=exclude_limited_upgradable,
            exclude_limited_non_upgradable=exclude_limited_non_upgradable,
            exclude_unique=exclude_unique,
            exclude_from_blockchain=exclude_from_blockchain,
            sort_by_price=sort_by_price,
        ),
        offset,
        page_limit(limit),
        **gift_ids(self),
    )
    return OwnedGifts._from_dict(self, payload)
