"""`Client.send_resold_gift` — buy a unique gift from its owner."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client

_GIFT_LINK = re.compile(r"^(?:https?://)?(?:t\.me|telegram\.me)/nft/([\w-]+)/?$")


async def send_resold_gift(
    self: Client,
    gift_link: str,
    new_owner_chat_id: int | str = "me",
    star_count: int | None = None,
) -> bool:
    """Buy a unique gift its owner sells, for yourself or as a gift to a chat.

    The price is paid in Telegram Stars from your balance. User accounts
    only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        gift_link: The gift: its ``t.me/nft/...`` link or its unique name
            (:attr:`~oxigram.types.UniqueGift.name`).
        new_owner_chat_id: Who gets the gift: a numeric chat id, a username
            (with or without ``@``), or ``"me"`` / ``"self"`` (the default)
            for yourself.
        star_count: The most Telegram Stars to pay: the gift's
            :attr:`~oxigram.types.GiftForResale.star_count`. A higher price,
            should the owner raise it, is refused. Left out, any price is
            paid.

    Returns:
        ``True`` on success.

    Raises:
        ValueError: ``gift_link`` is neither a gift link nor a gift name.

    Example:
        ```python
        async for item in app.search_gifts_for_resale(gift_id, 1, sort_by_price=True):
            await app.send_resold_gift(item.gift.name, star_count=item.star_count)
        ```
    """
    match = _GIFT_LINK.match(gift_link.strip())
    name = match.group(1) if match else gift_link.strip()
    if not re.fullmatch(r"[\w-]+", name):
        raise ValueError(f"{gift_link!r} is not a gift link or name")
    return bool(
        await self._call(
            self._require_client().send_resold_gift,
            name,
            await self._resolve_chat_id(new_owner_chat_id),
            star_count,
        )
    )
