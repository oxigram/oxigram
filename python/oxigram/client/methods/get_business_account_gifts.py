"""`Client.get_business_account_gifts` — the gifts a business account owns."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import OwnedGifts
from ._gifts import gift_filters, page_limit

if TYPE_CHECKING:
    from .. import Client


async def get_business_account_gifts(
    self: Client,
    business_connection_id: str,
    exclude_unsaved: bool = False,
    exclude_saved: bool = False,
    exclude_unlimited: bool = False,
    exclude_limited_upgradable: bool = False,
    exclude_limited_non_upgradable: bool = False,
    exclude_unique: bool = False,
    exclude_from_blockchain: bool = False,
    sort_by_price: bool = False,
    offset: str = "",
    limit: int = 100,
) -> OwnedGifts:
    """Get a page of the gifts a business account the bot manages received
    and owns. Each carries the ``owned_gift_id`` the gift methods take.

    Needs the connection's ``can_view_gifts_and_stars`` right. New in
    oxigram, past Pyrogram 2.0.106.

    Args:
        business_connection_id: The business connection to act through, as
            :attr:`~oxigram.types.BusinessConnection.id` holds it.
        exclude_unsaved: Leave out gifts not shown on the account's profile.
        exclude_saved: Leave out gifts shown on the account's profile.
        exclude_unlimited: Leave out gifts that can be bought any number of
            times.
        exclude_limited_upgradable: Leave out limited gifts that can be
            upgraded to unique ones.
        exclude_limited_non_upgradable: Leave out limited gifts that can't be
            upgraded to unique ones.
        exclude_unique: Leave out unique gifts.
        exclude_from_blockchain: Leave out gifts assigned from the TON
            blockchain, which can't be resold or transferred in Telegram.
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
        page = await app.get_business_account_gifts(connection_id, exclude_unique=True)
        for gift in page.gifts:
            if gift.convert_star_count:
                await app.convert_gift_to_stars(connection_id, gift.owned_gift_id)
        ```
    """
    payload = await self._call(
        self._require_client().get_owned_gifts,
        None,
        gift_filters(
            exclude_unsaved=exclude_unsaved,
            exclude_saved=exclude_saved,
            exclude_unlimited=exclude_unlimited,
            exclude_limited_upgradable=exclude_limited_upgradable,
            exclude_limited_non_upgradable=exclude_limited_non_upgradable,
            exclude_unique=exclude_unique,
            exclude_from_blockchain=exclude_from_blockchain,
            sort_by_price=sort_by_price,
        ),
        offset,
        page_limit(limit),
        business_connection_id,
    )
    return OwnedGifts._from_dict(self, payload)
