"""`Client.delete_business_account_gift` — delete a business account's gift."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def delete_business_account_gift(
    self: Client, business_connection_id: str, owned_gift_id: str
) -> bool:
    """Delete a regular gift a business account the bot manages owns,
    without getting Telegram Stars for it.

    Only gifts that aren't limited (their :attr:`~oxigram.types.Gift.total_count`
    is ``None``) and weren't refunded can be deleted. Needs the connection's
    ``can_convert_gifts_to_stars`` right. New in oxigram, past Pyrogram
    2.0.106.

    Args:
        business_connection_id: The business connection to act through, as
            :attr:`~oxigram.types.BusinessConnection.id` holds it.
        owned_gift_id: The gift, as :attr:`~oxigram.types.OwnedGiftRegular.owned_gift_id`
            holds it (see :meth:`Client.get_business_account_gifts`).

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.delete_business_account_gift(connection_id, gift.owned_gift_id)
        ```
    """
    return bool(
        await self._call(
            self._require_client().delete_business_account_gift,
            business_connection_id,
            owned_gift_id,
        )
    )
