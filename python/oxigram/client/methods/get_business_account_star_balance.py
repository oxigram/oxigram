"""`Client.get_business_account_star_balance` — a business account's Telegram Stars."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import StarAmount

if TYPE_CHECKING:
    from .. import Client


async def get_business_account_star_balance(
    self: Client, business_connection_id: str
) -> StarAmount:
    """Get how many Telegram Stars a business account the bot manages has.

    Needs the connection's ``can_view_gifts_and_stars`` right. New in
    oxigram, past Pyrogram 2.0.106.

    Args:
        business_connection_id: The business connection to act through, as
            :attr:`~oxigram.types.BusinessConnection.id` holds it.

    Returns:
        The balance.

    Example:
        ```python
        balance = await app.get_business_account_star_balance(connection_id)
        print(balance.amount)
        ```
    """
    payload = await self._call(self._require_client().get_my_star_balance, business_connection_id)
    balance = StarAmount._from_dict(payload)
    return balance if balance is not None else StarAmount(amount=0)
