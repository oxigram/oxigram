"""What the owned-gift methods share: their filters, in the core's form."""

from __future__ import annotations

from typing import Any


def gift_filters(
    *,
    exclude_unsaved: bool = False,
    exclude_saved: bool = False,
    exclude_unlimited: bool = False,
    exclude_limited_upgradable: bool = False,
    exclude_limited_non_upgradable: bool = False,
    exclude_unique: bool = False,
    exclude_from_blockchain: bool = False,
    sort_by_price: bool = False,
) -> dict[str, Any]:
    """The ``filters`` the core's ``get_owned_gifts`` takes."""
    return {
        "exclude_unsaved": exclude_unsaved,
        "exclude_saved": exclude_saved,
        "exclude_unlimited": exclude_unlimited,
        "exclude_limited_upgradable": exclude_limited_upgradable,
        "exclude_limited_non_upgradable": exclude_limited_non_upgradable,
        "exclude_unique": exclude_unique,
        "exclude_from_blockchain": exclude_from_blockchain,
        "sort_by_price": sort_by_price,
    }


def page_limit(limit: int) -> int:
    """A page size Telegram accepts: 1 to 100."""
    return max(1, min(limit, 100))
