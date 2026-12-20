"""`Client.get_star_transactions` — the bot's Telegram Stars transactions."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import StarTransaction, StarTransactions

if TYPE_CHECKING:
    from .. import Client

# Telegram's largest page.
_PAGE = 100


async def get_star_transactions(
    self: Client,
    offset: int = 0,
    limit: int = 100,
) -> StarTransactions:
    """Get the bot's Telegram Stars transactions, newest first.

    New in oxigram, past Pyrogram 2.0.106.

    Args:
        offset: How many of the newest transactions to skip.
        limit: How many transactions to get, 1 to 100.

    Returns:
        The transactions.

    Example:
        ```python
        result = await app.get_star_transactions(limit=10)
        for transaction in result.transactions:
            print(transaction.id, transaction.amount, transaction.source)
        ```
    """
    limit = max(1, min(limit, _PAGE))
    wanted = max(0, offset) + limit
    native = self._require_client()
    found: list[StarTransaction] = []
    page_offset = ""
    while len(found) < wanted:
        page = await self._call(
            native.get_star_transactions, page_offset, min(_PAGE, wanted - len(found))
        )
        found.extend(StarTransaction._from_dict(self, item) for item in page["transactions"])
        page_offset = page.get("next_offset") or ""
        if not page_offset or not page["transactions"]:
            break
    return StarTransactions(transactions=found[max(0, offset) : wanted])
