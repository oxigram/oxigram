"""`Client.get_my_star_balance` — the account's Telegram Stars."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import StarAmount

if TYPE_CHECKING:
    from .. import Client


async def get_my_star_balance(self: Client) -> StarAmount:
    """Get how many Telegram Stars the account has.

    New in oxigram, past Pyrogram 2.0.106.

    Returns:
        The balance.

    Example:
        ```python
        balance = await app.get_my_star_balance()
        print(balance.amount)
        ```
    """
    payload = await self._call(self._require_client().get_my_star_balance)
    balance = StarAmount._from_dict(payload)
    return balance if balance is not None else StarAmount(amount=0)
