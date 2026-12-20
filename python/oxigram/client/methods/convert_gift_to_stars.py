"""`Client.convert_gift_to_stars` — trade a business account's gift for Stars."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def convert_gift_to_stars(
    self: Client, business_connection_id: str, owned_gift_id: str
) -> bool:
    """Convert a regular gift a business account the bot manages received
    to Telegram Stars, for the account.

    Needs the connection's ``can_convert_gifts_to_stars`` right. New in
    oxigram, past Pyrogram 2.0.106.

    Args:
        business_connection_id: The business connection to act through, as
            :attr:`~oxigram.types.BusinessConnection.id` holds it.
        owned_gift_id: The gift, as :attr:`~oxigram.types.OwnedGiftRegular.owned_gift_id`
            holds it (see :meth:`Client.get_business_account_gifts`).

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.convert_gift_to_stars(connection_id, gift.owned_gift_id)
        ```
    """
    return bool(
        await self._call(
            self._require_client().convert_gift_to_stars, business_connection_id, owned_gift_id
        )
    )
